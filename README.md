# Rabid Flamingos family hub

One app for a family's calendar, recipes, dinners, summer camps and trips. It replaces the separate calendar and recipes apps.

**FastAPI + MongoDB (Beanie) + React/TypeScript/Tailwind.** All logic is in the API, so agents can do anything the web app can.

## Data

People (`users`) belong to a **family**. Calendar weeks, recipes, meals, camps and trips belong to the family. A new account starts its own family; an invite code (Family page) moves someone into yours.

| Area | API | Notes |
|---|---|---|
| Calendar | `/api/weeks`, `/api/settings` | Same paths as the old calendar app. Responses also carry that week's camps and dinners. |
| Events | `/api/events` | Add one event by date. |
| Recipes | `/api/recipes`, `/api/imports`, `/api/photos` | Same paths as the old recipes app. Links are read from page data; photos by a vision model (`LLM_API_KEY`) or by an agent from the queue. |
| Meals | `/api/meals`, `/api/meals/shopping` | One dinner per day; the list is built from planned recipes. |
| Camps | `/api/camps`, `/api/camps/plan`, `/api/camps/weeks` | Each child's summer by week, gaps, cost, deadlines. |
| Trips | `/api/trips` | Bookings, ideas, to-dos, packing. |
| Today | `/api/today?day=YYYY-MM-DD` | One day at a glance. |

**Agents:** on the Family page, download the skills and create a token. Full API at `/api/agent` and `/api/openapi.json`.

## Run

```bash
cp .env.example .env     # set JWT_SECRET; in Docker use mongodb://host.docker.internal:27017
uv sync && uv run uvicorn api.main:app --reload --port 8040
cd frontend && npm install && npm run dev     # http://localhost:8110
uv run pytest            # needs MongoDB; uses throwaway *_test databases
cd frontend && npm test
```

## Moving from the old apps

`scripts/migrate.py` copies accounts, calendar weeks, settings, recipes and pictures. It never writes to the old databases, does nothing without `--apply`, and can be run again safely.

```bash
python -m scripts.migrate --family you@example.com,partner@example.com           # dry run
python -m scripts.migrate --family you@example.com,partner@example.com --apply
```

* People are matched by email. Passwords and Google sign-in keep working. If the two apps had different passwords, the calendar one wins.
* Grouping two people merges their calendars: events are combined and both sets of notes kept. Where both had an HTML page for a week, the newer one is kept and the report says so.
* Records already in the hub are left alone unless you add `--overwrite`, which replaces them with the old apps' versions.
* `--skip EMAIL` leaves an account and its data behind.
* Calendar weeks with no owner (from before accounts) are skipped; `--unowned-weeks EMAIL` keeps the ones with content.
* Old agent tokens stop working: create a new one in the hub and point the agent at its address.
* Password reset links in flight are not copied.

See `deploy/README.md` for the Raspberry Pi steps.
