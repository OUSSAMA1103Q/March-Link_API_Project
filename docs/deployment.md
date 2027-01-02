# MarchéLink API on Vercel Hobby

This note prepares the Flask API for Vercel Hobby. It does not deploy the API, the Cloudflare Pages frontend, or Neon. Secret values stay in the Vercel dashboard or in a private `backend/.env`. Do not commit `backend/.env`, database URLs, passwords, or Google client secrets.

The frontend stays on Cloudflare Pages at `https://marchelink.pages.dev`. The database stays on Neon. This branch does not publish Pages and does not change the live Neon schema.

## Hosts

| Piece | Host | Notes |
| --- | --- | --- |
| Backend API | Vercel Hobby project | Root Directory `backend`. Flask runs as one Python function. |
| Frontend | Cloudflare Pages project `marchelink` | Static files from `frontend/`. Not deployed from this branch. |
| Database | Neon PostgreSQL, project `marchelink`, region `aws-eu-central-1` | API uses the pooled URL. Migrations use the direct URL. |

Vercel sets `VERCEL=1`. On that host the API refuses SQLite, does not create `backend/instance/`, does not use file-based sessions, and does not run `db.create_all()`, seed helpers, or `flask db upgrade` on import or cold start.

## Vercel project settings

Create or open a Vercel Hobby project for this repository. Use these settings. Leave values that are not listed at the dashboard default.

| Setting | Value |
| --- | --- |
| Framework Preset | Flask |
| Root Directory | `backend` |
| Build Command | Leave empty. Vercel installs `backend/requirements.txt`. |
| Output Directory | Leave empty. This is not a static site. |
| Install Command | Leave empty. |
| Node.js Version | Not used |
| Python version | `3.12`, from `backend/.python-version` |
| Function region | `fra1` (Frankfurt). `backend/vercel.json` sets this so the function sits next to Neon `aws-eu-central-1`. Hobby allows one region. |
| Production Branch | Do not point production at this branch until the owner chooses to deploy. This preparation does not deploy. |

`backend/vercel.json` also sets:

- `"framework": "flask"`
- Flask function `app.py` with `maxDuration` 60 seconds
- `excludeFiles` for local SQLite files, `.env` files, and caches

Do not set a Vercel Build Command that runs `flask db upgrade`. Migrations are a separate owner step.

Hobby limits that matter here: 300 second maximum function duration, 2 GB memory, one function region, and a 500 MB Python bundle. This API does not need a longer duration.

After the project exists, copy the production hostname from Vercel: Project → Settings → Domains, or the deployment URL on the project overview. The pattern is:

```text
https://<vercel-production-host>
```

Do not invent that hostname before the project exists. Preview deployments get a different hostname. Google sign-in must use the hostname that will receive the callback.

## Environment variable names

Set these on the Vercel project for Production. Do not put values in git. Names only:

| Name | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask secret. Required. |
| `JWT_SECRET_KEY` | JWT signing secret. Required. |
| `DATABASE_URL` | Neon **pooled** connection string. The host contains `-pooler`. Required on Vercel. |
| `CORS_ORIGINS` | Extra browser origins. Set to `https://marchelink.pages.dev`. |
| `FRONTEND_URL` | Browser origin that receives the Google callback redirect. Set to `https://marchelink.pages.dev`. |
| `GOOGLE_CLIENT_ID` | Google OAuth web client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth web client secret |
| `GOOGLE_REDIRECT_URI` | Must match the Google client exactly. After the Vercel host is known: `https://<vercel-production-host>/api/auth/google/callback` |
| `ADMIN_EMAIL` | Optional. Vercel does not seed an admin on cold start. |
| `ADMIN_PASSWORD` | Optional. Not used on Vercel cold start. |
| `ADMIN_FULL_NAME` | Optional admin display name |

Vercel supplies `VERCEL=1` itself. Do not add a SQLite `DATABASE_URL` on Vercel.

Local `.env.example` still lists the local names `FLASK_APP` and `PORT`. Vercel does not need `PORT`. Gunicorn is not the Vercel start path.

CORS still allows the local frontend origins `http://127.0.0.1:8080` and `http://localhost:8080`, plus `CORS_ORIGINS`. A `*` value is ignored.

## Neon

Keep the existing Neon project. Do not create a second production database for this preparation.

1. In the Neon Console, open `marchelink`.
2. Click **Connect**.
3. Turn **Connection pooling** on.
4. Copy that pooled string into Vercel `DATABASE_URL`. Do not paste the string into git, chat, or this document.
5. Keep the **direct** string, pooling off, for backups and `flask db upgrade` only. The direct host does not contain `-pooler`.

The API rewrites `postgres://` and `postgresql://` to `postgresql+psycopg2://`. On Vercel it uses `pool_pre_ping` and SQLAlchemy `NullPool`, because Neon already pools connections.

## Migrations

Migrations are a separate step. They do not run on each Vercel request or cold start.

The live Neon schema was last recorded at Alembic revision `8f3c1a90b2d4`. This API code also needs revision `c4e8a21b90f3` for market sections, catalogue, and stock. Do not run that upgrade until the owner is ready, and do not run it from this preparation task.

Owner steps, when ready:

1. Back up Neon first. On this Free project, create a manual snapshot, or take a `pg_dump` with the **direct** connection string. Snapshot and dump steps are in the project persistence notes. Do not use the pooled URL for `pg_dump`.
2. On a trusted machine, from `backend/`, set `DATABASE_URL` to the Neon **direct** URL. Do not echo the value.
3. Run:

```bash
flask --app app db upgrade
```

4. Confirm `alembic_version` is `c4e8a21b90f3`.
5. Only then point the Vercel API at the pooled URL and send traffic.

If the backup is missing, stop. Do not upgrade first.

## Frontend API address

Cloudflare Pages is not deployed from this branch. When the owner later publishes `frontend/`:

1. Copy the Vercel production origin, for example `https://<vercel-production-host>`.
2. In `frontend/js/config.js`, set `HOSTED_API_BASE` to that origin.
3. In `frontend/_headers`, add the same origin to `connect-src`.
4. Upload `frontend/` to the existing Pages project.

Local pages still default to `http://127.0.0.1:5000`. The `?api=` override still accepts only localhost URLs. `HOSTED_API_BASE` starts blank so this branch does not hardcode a guessed Vercel hostname or the old Render hostname.

## Google redirect URI

The current live Google redirect, from the previous Render host, is:

```text
https://marchelink-api-x5ai.onrender.com/api/auth/google/callback
```

The current frontend origin is:

```text
https://marchelink.pages.dev
```

The new redirect must use the Vercel API host. The hostname is unknown until the Vercel project exists.

1. Create the Vercel project with the settings above. Do not deploy from this preparation unless the owner later chooses to.
2. Copy the production hostname from Vercel Project → Settings → Domains, or from the production deployment URL.
3. Build the redirect URI:

```text
https://<copied-vercel-production-host>/api/auth/google/callback
```

4. In Google Cloud Console, open the Web application OAuth client.
5. Under Authorized redirect URIs, add that exact Vercel callback. Keep the local URI `http://127.0.0.1:5000/api/auth/google/callback` if local Google sign-in is still needed.
6. Leave the old Render callback in place until the Vercel API is the host you intend to use. Then remove the Render URI if it is no longer needed.
7. On Vercel, set `GOOGLE_REDIRECT_URI` to the same Vercel callback, and set `FRONTEND_URL` to `https://marchelink.pages.dev`.
8. Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in the Vercel dashboard. Do not commit those values.

Until Google credentials and the Vercel redirect are set, `GET /api/auth/google/start` returns 503 with `Google sign-in is not configured`.

The API also serves `GET /google2ee7536e1921e8ec.html` for Search Console, using the committed verification file. A new Vercel hostname is a new site in Search Console if that property is verified on the API host.

Privacy and terms pages are frontend Pages files, not API routes. This API host change does not serve `/privacy` or `/terms`.

## Login and register rate limits

Login and register stay limited to 20 attempts per IP per 15 minutes. Those counters live in process memory.

On Vercel, each serverless instance has its own memory. The limit is not shared across instances, and a cold start clears that instance's counters. The current schema has no login-attempt table. Reusing `oauth_login_attempts` would mix Google sign-in state with password-login counters. A safe database-backed limit would need a new table, which this preparation does not add. Treat the hosted limit as weaker than the local single-process limit.

## What this preparation does not do

- It does not deploy Vercel, Cloudflare Pages, Render, or Neon.
- It does not merge this branch.
- It does not write to the live Neon database.
- It does not run live migrations.
