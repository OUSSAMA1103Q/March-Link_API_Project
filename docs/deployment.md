# MarchéLink deployment

The API runs on Render. The database is Neon PostgreSQL. The frontend is a static site for Cloudflare Pages.

Secret values stay in the host dashboards or in a private `backend/.env`. Do not commit `backend/.env`, database URLs, passwords, API keys, or Google client secrets.

## Live addresses

| Piece | URL |
| --- | --- |
| API | `https://marchelink-api-x5ai.onrender.com` |
| Swagger | `https://marchelink-api-x5ai.onrender.com/apidocs` |
| Frontend | `https://marchelink.pages.dev` |
| Database | Neon project `marchelink` in `aws-eu-central-1`. The connection string is not stored in git. |

The Render service is on the free plan, so the API can sleep after idle time. The first request after sleep can take longer.

## Hosts

| Piece | Host | Notes |
| --- | --- | --- |
| Database | Neon PostgreSQL | `DATABASE_URL` on Render. Use the pooled URL for the API. Use the direct URL for `flask db upgrade`. |
| Backend API | Render web service `marchelink-api` | Root directory `backend`. Start command `bash start.sh`. |
| Frontend | Cloudflare Pages project `marchelink` | Static files from `frontend/`. The browser calls the Render API. |

`start.sh` runs `flask db upgrade`, then `gunicorn --bind 0.0.0.0:$PORT app:app`. Local `flask run` still uses `db.create_all()` and does not need this script.

## Environment variable names

| Name | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask secret |
| `JWT_SECRET_KEY` | JWT signing secret |
| `CORS_ORIGINS` | Comma-separated extra browser origins. Set this to the Cloudflare Pages origin. |
| `GOOGLE_CLIENT_ID` | Google OAuth web client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth web client secret |
| `GOOGLE_REDIRECT_URI` | Must match the Google client. Production value is the Render callback URL. |
| `FRONTEND_URL` | Browser origin that receives the Google callback redirect |
| `DATABASE_URL` | Neon PostgreSQL URL on Render. SQLite locally. |
| `ADMIN_EMAIL` | Optional admin bootstrap email |
| `ADMIN_PASSWORD` | Optional admin bootstrap password |
| `ADMIN_FULL_NAME` | Optional admin display name |
| `FLASK_APP` | `app.py` |
| `PORT` | HTTP port; Render sets this |
| `PYTHON_VERSION` | Render Python runtime pin in `render.yaml` |

CORS still allows the local frontend origins `http://127.0.0.1:8080` and `http://localhost:8080`. The API does not allow every origin. Access tokens expire after 8 hours.

## Render API

```text
root directory: backend
build: pip install -r requirements.txt
start: bash start.sh
health check: /
```

`render.yaml` records that shape. `psycopg2-binary==2.9.11` stays pinned.

Checked live addresses:

- API health: `https://marchelink-api-x5ai.onrender.com/`
- Swagger: `https://marchelink-api-x5ai.onrender.com/apidocs`

## Neon

Create a Neon project and database. Put the pooled connection string in Render as `DATABASE_URL`. Run migrations with the direct connection string before relying on the first boot:

```bash
cd backend
flask db upgrade
```

`start.sh` runs the same upgrade on each Render start. `pool_pre_ping` is enabled for PostgreSQL so a slept Neon compute does not leave a stale connection.

## Cloudflare Pages frontend

Publish the `frontend/` folder. On a hosted page, `frontend/js/config.js` uses the Render API origin. Local pages still default to `http://127.0.0.1:5000`. The `?api=` override still accepts only localhost URLs.

Set Render `CORS_ORIGINS` to `https://marchelink.pages.dev`. Set `FRONTEND_URL` to that same origin.

`frontend/_headers` sets browser security headers, including a Content-Security-Policy that allows the Render API.

Public pages that do not require a login. These URLs return 200:

- `https://marchelink.pages.dev/privacy`
- `https://marchelink.pages.dev/terms`

`/privacy.html` and `/terms.html` redirect to those pages.

The Pages project is a Direct Upload project. Pushing `feature/cloud-deployment` does not publish those files by itself. Upload the `frontend/` folder again after a frontend change.

## Google sign-in on the deployed site

Email and password login works without Google credentials. Google sign-in stays off until a production redirect URI is registered.

When Google credentials are available:

1. In Google Cloud Console, open the Web application OAuth client.
2. Add the production redirect URI `https://marchelink-api-x5ai.onrender.com/api/auth/google/callback`.
3. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, and `FRONTEND_URL` on Render. Do not commit those values.
4. Restart the Render service.

Until then, `GET /api/auth/google/start` returns 503 with `Google sign-in is not configured`.

## What this deploy does not change

Workflow steps, building numbers, map positions, and habata names remain student MVP assumptions. They are not confirmed Bir El Kassaa market rules.
