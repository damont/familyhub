"""Copy users and data from the old calendar and recipes apps into the family hub.

The old databases are only ever read. Without --apply nothing is written anywhere.

    python -m scripts.migrate                       # dry run: says what would happen
    python -m scripts.migrate --apply               # copy
    python -m scripts.migrate --apply --overwrite   # also replace records already in the hub

People are matched by email (ignoring case). Each gets their own family unless grouped:
    --family you@example.com,partner@example.com    (first address founds the family; repeatable)

Leave an account behind with --skip EMAIL (repeatable).
Running it again is safe: records already in the hub are left alone unless --overwrite.
Connection settings come from flags or CALENDAR_MONGODB_URL / RECIPES_MONGODB_URL / MONGODB_URL.
"""
import argparse
import asyncio
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorClient

from api.utils.dates import get_week_end, get_week_start

LIST_FIELDS = ("weekend_plans", "weekday_events", "sports")


class MigrationError(Exception):
    pass


class Report:
    def __init__(self):
        self.counts: dict[str, dict[str, int]] = {}
        self.warnings: list[str] = []

    def add(self, collection: str, key: str, n: int = 1) -> None:
        row = self.counts.setdefault(collection, {})
        row[key] = row.get(key, 0) + n

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def text(self, apply: bool) -> str:
        lines = ["MIGRATION " + ("APPLIED" if apply else "DRY RUN (nothing was written)")]
        for name, row in self.counts.items():
            lines.append(f"  {name:16} " + ", ".join(f"{k}={v}" for k, v in row.items()))
        lines.append(f"  warnings: {len(self.warnings)}")
        lines += [f"    - {w}" for w in self.warnings]
        return "\n".join(lines)


async def _all(db, name: str) -> list[dict]:
    return await db[name].find({}).sort("_id", 1).to_list(None) if db is not None else []


def _family_groups(specs: list[str]) -> list[list[str]]:
    groups = [[e.strip().lower() for e in spec.split(",") if e.strip()] for spec in specs]
    seen: set[str] = set()
    for email in (e for g in groups for e in g):
        if email in seen:
            raise MigrationError(f"{email} is listed in more than one --family")
        seen.add(email)
    return [g for g in groups if g]


def _merge_weeks(docs: list[dict], family_id: str, start: datetime, report: Report) -> dict:
    """One family week from one or more old calendar weeks (several people, or duplicates)."""
    docs = sorted(docs, key=lambda d: d.get("updated_at") or datetime.min)
    base = {k: v for k, v in docs[0].items() if k != "user_id"}
    base.update(family_id=family_id, week_start=start, week_end=base.get("week_end") or get_week_end(start))
    for field in ("children_present", *LIST_FIELDS):
        merged: list = []
        for doc in docs:
            merged += [item for item in doc.get(field) or [] if item not in merged]
        base[field] = merged
    notes: list[str] = []
    for doc in docs:
        if doc.get("notes") and doc["notes"] not in notes:
            notes.append(doc["notes"])
    base["notes"] = "\n\n".join(notes) or None
    pages = [d for d in docs if (d.get("html_page") or "").strip()]
    newest = max(pages, key=lambda d: d.get("html_page_updated_at") or datetime.min) if pages else None
    base["html_page"] = newest["html_page"] if newest else None
    base["html_page_updated_at"] = newest.get("html_page_updated_at") if newest else None
    if len({d["html_page"] for d in pages}) > 1:
        report.warn(f"Week {start:%Y-%m-%d}: more than one HTML page; kept the newest")
    if len(docs) > 1:
        report.add("weeks", "merged_together", len(docs) - 1)
    base["updated_at"] = docs[-1].get("updated_at") or base.get("updated_at")
    return base


async def migrate(
    calendar_db,
    recipes_db,
    target_db,
    *,
    families: list[str] | None = None,
    uploads_from: str | None = None,
    unowned_weeks: str | None = None,
    skip: list[str] | None = None,
    uploads_to: str | None = None,
    apply: bool = False,
    overwrite: bool = False,
) -> Report:
    report = Report()
    now = datetime.now(timezone.utc)
    groups = _family_groups(families or [])
    if apply:
        # The same unique rules the app creates, in case the app has not started yet.
        await target_db.users.create_index("email", unique=True)
        await target_db.weeks.create_index([("family_id", 1), ("week_start", 1)], unique=True, name="family_week")

    async def put(name: str, doc: dict, match: dict) -> None:
        existing = await target_db[name].find_one(match, {"_id": 1})
        if existing and not overwrite:
            report.add(name, "already_there")
            return
        report.add(name, "replaced" if existing else "copied")
        if not apply:
            return
        if existing:
            await target_db[name].replace_one({"_id": existing["_id"]}, {**doc, "_id": existing["_id"]})
        else:
            await target_db[name].insert_one(doc)

    # ---- people ----------------------------------------------------------------
    skipped = {e.strip().lower() for e in skip or []}
    both = skipped & {e for g in groups for e in g}
    if both:
        raise MigrationError("Listed in both --family and --skip: " + ", ".join(sorted(both)))
    people: dict[str, dict] = {}  # email -> {"calendar": [...], "recipes": [...]}
    for app, db in (("calendar", calendar_db), ("recipes", recipes_db)):
        for user in await _all(db, "users"):
            email = (user.get("email") or "").strip().lower()
            if not email:
                report.warn(f"A {app} user ({user['_id']}) has no email; skipped with their data")
                continue
            if email in skipped:
                report.add("source_users", "skipped_on_request")
                continue
            people.setdefault(email, {"calendar": [], "recipes": []})[app].append(user)
            report.add("source_users", app)
    unknown = [e for g in groups for e in g if e not in people]
    if unknown:
        raise MigrationError("No account with this email in either app: " + ", ".join(unknown))

    heir = unowned_weeks.strip().lower() if unowned_weeks else None
    if heir and heir not in people:
        raise MigrationError(f"No account with this email in either app: {heir}")

    target_users = {u["email"]: u for u in await _all(target_db, "users")}
    new_id = {e: (target_users.get(e) or (s["calendar"] + s["recipes"])[0])["_id"] for e, s in people.items()}
    grouped = {email: group for group in groups for email in group}
    family_of: dict[str, str] = {}
    for email in people:
        if email in grouped:
            family_of[email] = str(new_id[grouped[email][0]])
        else:
            family_of[email] = (target_users.get(email) or {}).get("family_id") or str(new_id[email])

    owner: dict[tuple[str, str], str] = {}  # (app, old user id) -> family id
    user_docs: list[dict] = []
    for email, sources in people.items():
        records = sources["calendar"] + sources["recipes"]  # calendar first: it wins conflicts
        for app in ("calendar", "recipes"):
            for old in sources[app]:
                owner[(app, str(old["_id"]))] = family_of[email]
        passwords = {r["hashed_password"] for r in records if r.get("hashed_password")}
        if len(passwords) > 1:
            report.warn(f"{email}: different password records in the old accounts; the calendar password is the one kept")

        def first(field: str):
            return next((r[field] for r in records if r.get(field)), None)

        doc = {
            "_id": new_id[email],
            "email": email,
            "display_name": first("display_name") or first("username"),
            "hashed_password": first("hashed_password"),
            "google_sub": first("google_sub"),
            "email_verified": any(r.get("email_verified", True) for r in records),
            "is_active": all(r.get("is_active", True) for r in records),
            "family_id": family_of[email],
            "created_at": min((r["created_at"] for r in records if r.get("created_at")), default=now),
            "updated_at": now,
        }
        user_docs.append(doc)
        await put("users", doc, {"email": email})
        existing = target_users.get(email)
        if existing and not overwrite and existing.get("family_id") != family_of[email]:
            # Grouping still applies to people who are already in the hub.
            report.add("users", "moved_family")
            if apply:
                await target_db.users.update_one({"_id": existing["_id"]}, {"$set": {"family_id": family_of[email]}})

    # ---- families and their settings --------------------------------------------
    for family_id in sorted(set(family_of.values())):
        emails = sorted((e for e in people if family_of[e] == family_id), key=lambda e: str(new_id[e]) != family_id)
        children: dict[str, dict] = {}
        months = []
        for email in emails:
            for old in people[email]["calendar"]:
                settings = old.get("settings") or {"child_groups": old.get("child_groups", [])}
                months.append(settings.get("default_months_out") or 3)
                for child in settings.get("child_groups") or []:
                    kept = children.setdefault(child["id"], child)
                    if kept.get("name") != child.get("name"):
                        report.warn(f"Child id '{child['id']}' has two names ({kept.get('name')!r}, "
                                    f"{child.get('name')!r}); kept the first")
        founder = next((d for d in user_docs if str(d["_id"]) == family_id), None)
        if founder is None:
            continue  # joining a family that already exists in the hub
        name = (founder["display_name"] or founder["email"].split("@")[0]).split()[0]
        doc = {"_id": founder["_id"], "name": f"{name}'s family", "child_groups": list(children.values()),
               "default_months_out": max(months, default=3), "invite_code": None, "invite_expires_at": None,
               "created_at": now}
        await put("families", doc, {"_id": founder["_id"]})

    # ---- calendar weeks ----------------------------------------------------------
    weeks: dict[tuple[str, datetime], list[dict]] = {}
    skipped_ids = {str(u["_id"]) for u in await _all(calendar_db, "users")
                   if (u.get("email") or "").strip().lower() in skipped}
    unowned = {"empty": 0, "with_content": 0}
    for week in await _all(calendar_db, "weeks"):
        report.add("source_records", "weeks")
        family_id = owner.get(("calendar", str(week.get("user_id"))))
        if str(week.get("user_id")) in skipped_ids:
            report.add("weeks", "skipped_account")
            continue
        if family_id is None:
            has_content = any(week.get(k) for k in ("children_present", *LIST_FIELDS, "notes", "html_page"))
            # Weeks from before the calendar had accounts. Empty ones hold nothing worth keeping.
            if not (heir and has_content):
                unowned["with_content" if has_content else "empty"] += 1
                continue
            family_id = family_of[heir]
        weeks.setdefault((family_id, get_week_start(week["week_start"])), []).append(week)
    if unowned["empty"]:
        report.add("weeks", "unowned_empty_skipped", unowned["empty"])
    if unowned["with_content"]:
        report.warn(f"{unowned['with_content']} week(s) with content have no known owner and were skipped. "
                    "To keep them add --unowned-weeks EMAIL")
    for (family_id, start), docs in sorted(weeks.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        await put("weeks", _merge_weeks(docs, family_id, start, report), {"family_id": family_id, "week_start": start})

    # ---- recipes, pictures, imports ----------------------------------------------
    for name in ("recipes", "photos", "recipe_imports"):
        for record in await _all(recipes_db, name):
            report.add("source_records", name)
            family_id = owner.get(("recipes", str(record.get("user_id"))))
            if family_id is None:
                report.warn(f"{name} {record['_id']} belongs to no known user; skipped")
                continue
            doc = {k: v for k, v in record.items() if k != "user_id"}
            doc["family_id"] = family_id
            if name == "recipe_imports" and doc.get("status") == "processing":
                doc.update(status="queued", claimed_at=None)
            await put(name, doc, {"_id": record["_id"]})
            if name == "photos":
                _copy_file(record["storage_key"], uploads_from, uploads_to, apply, overwrite, report)

    if apply:
        for doc in user_docs:
            if not await target_db.users.find_one({"email": doc["email"]}):
                raise MigrationError(f"Check failed: {doc['email']} is not in the hub")
    return report


def _copy_file(key: str, source: str | None, target: str | None, apply: bool, overwrite: bool, report: Report) -> None:
    if not source or not target:
        report.add("picture_files", "not_copied")
        return
    src, dst = (Path(source) / key).resolve(), (Path(target) / key).resolve()
    if Path(source).resolve() not in src.parents or Path(target).resolve() not in dst.parents:
        report.warn(f"Picture path {key!r} points outside the uploads folder; skipped")
        return
    if not src.is_file():
        report.add("picture_files", "missing")
        report.warn(f"Picture file not found: {key}")
    elif dst.is_file() and not overwrite:
        report.add("picture_files", "already_there")
    else:
        report.add("picture_files", "copied")
        if apply:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


async def main(argv: list[str] | None = None) -> int:
    env = os.environ.get
    default = env("MONGODB_URL", "mongodb://localhost:27017")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--calendar-url", default=env("CALENDAR_MONGODB_URL", default))
    p.add_argument("--calendar-db", default=env("CALENDAR_MONGODB_DB_NAME", "calendarapp"))
    p.add_argument("--recipes-url", default=env("RECIPES_MONGODB_URL", default))
    p.add_argument("--recipes-db", default=env("RECIPES_MONGODB_DB_NAME", "recipes"))
    p.add_argument("--target-url", default=default)
    p.add_argument("--target-db", default=env("MONGODB_DB_NAME", "family_hub"))
    p.add_argument("--uploads-from", default=env("RECIPES_UPLOAD_DIR"))
    p.add_argument("--uploads-to", default=env("UPLOAD_DIR"))
    p.add_argument("--family", action="append", default=[], metavar="EMAIL,EMAIL")
    p.add_argument("--skip", action="append", default=[], metavar="EMAIL", help="leave this account and its data behind")
    p.add_argument("--unowned-weeks", metavar="EMAIL", help="who gets calendar weeks that have no owner")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(argv)

    if (a.target_url, a.target_db) in ((a.calendar_url, a.calendar_db), (a.recipes_url, a.recipes_db)):
        print("The target must be a different database from the old apps.", file=sys.stderr)
        return 2
    clients = [AsyncIOMotorClient(u, serverSelectionTimeoutMS=8000) for u in (a.calendar_url, a.recipes_url, a.target_url)]
    try:
        for client, db, url_name in ((clients[0], a.calendar_db, "calendar"), (clients[1], a.recipes_db, "recipes")):
            if not await client[db].users.count_documents({}, limit=1):
                print(f"Warning: the {url_name} database '{db}' has no users. Is the name right?", file=sys.stderr)
        report = await migrate(
            clients[0][a.calendar_db], clients[1][a.recipes_db], clients[2][a.target_db],
            families=a.family, unowned_weeks=a.unowned_weeks, skip=a.skip, uploads_from=a.uploads_from, uploads_to=a.uploads_to,
            apply=a.apply, overwrite=a.overwrite,
        )
    except MigrationError as exc:
        print(f"Migration stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        for client in clients:
            client.close()
    print(report.text(a.apply))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
