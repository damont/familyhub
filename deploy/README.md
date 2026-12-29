# Deploying to piservices

## First time
1. Get the repo to `~/piservices/hub`.
2. Create `.env` from `.env.example`: a new `JWT_SECRET`, `MONGODB_URL`, `FRONTEND_BASE_URL=https://rabidflamingos.com`, `ALLOW_REGISTRATION=false` (migrated accounts already exist), and the Google, SMTP and LLM settings from the old apps. Set `CALENDAR_MONGODB_URL` and `RECIPES_MONGODB_URL` to the values in their `.env` files.
3. Gateway: a server block for `rabidflamingos.com` proxying to `hub-frontend:80` with `client_max_body_size 40m`, a `cloudflared.yml` ingress entry and a DNS record (same pattern as the recipes app).
4. Add the hub's origin to the Google sign-in client.

```bash
F="-f docker-compose.yml -f compose.piservices.yml"
docker compose $F up -d --build
docker compose $F run --rm --build migrate --family you@example.com,partner@example.com          # dry run: read it
docker compose $F run --rm migrate --family you@example.com,partner@example.com --apply
```

`migrate` mounts the old recipes picture volume read-only. Check its name with `docker volume ls`; set `OLD_RECIPES_VOLUME` if it isn't `recipes_recipes-uploads`.

## Cutover
Keep the old apps running until you have checked the hub. Changes made in the old apps after the copy are not in the hub. To refresh, run with `--apply --overwrite` **before** anyone edits in the hub, because it replaces hub records with the old ones. Then turn the old apps off.

## Redeploys
`git pull --ff-only && docker compose $F up -d --build`
