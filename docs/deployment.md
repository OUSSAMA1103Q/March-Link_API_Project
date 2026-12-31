# MarchéLink deployment preparation

This document lists the later deploy shape. **Nothing has been deployed.** Render, Neon, GitHub Pages, and any other host were not used in this stage.

## What is ready

- Gunicorn start command for the Flask app
- `Procfile` and `render.yaml` with environment variable **names** only
- Docker image for the API
- Local Compose file for API and frontend, plus an optional Postgres overlay
- `.env.example` with blank secrets
- PostgreSQL driver in `backend/requirements.txt`

## Environment variable names

Set values on the host or in a private `backend/.env`. Do not commit secret values.

| Name | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask secret |
| `JWT_SECRET_KEY` | JWT signing secret |
| `CORS_ORIGINS` | Optional extra browser origins for a later frontend host |
| `GOOGLE_CLIENT_ID` | Google OAuth web client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth web client secret |
| `GOOGLE_REDIRECT_URI` | Must match the Google client. Local and Docker: `http://127.0.0.1:5000/api/auth/google/callback` |
| `FRONTEND_URL` | Browser origin that receives the Google callback redirect. Local and Docker: `http://127.0.0.1:8080` |
| `DATABASE_URL` | SQLite locally, PostgreSQL or Neon later |
| `ADMIN_EMAIL` | Optional admin bootstrap email |
| `ADMIN_PASSWORD` | Optional admin bootstrap password |
| `ADMIN_FULL_NAME` | Optional admin display name |
| `FLASK_APP` | `app.py` |
| `PORT` | HTTP port; Render sets this |
| `PYTHON_VERSION` | Render Python runtime pin in `render.yaml` |

Local-only Compose profile names, not production secrets:

| Name | Purpose |
| --- | --- |
| `POSTGRES_USER` | Local Compose Postgres user |
| `POSTGRES_PASSWORD` | Local Compose Postgres password |
| `POSTGRES_DB` | Local Compose Postgres database name |

## Later API host

A Python host can use:

```text
root directory: backend
build: pip install -r requirements.txt
start: gunicorn --bind 0.0.0.0:$PORT app:app
```

`render.yaml` records that shape for Render. Applying it is a later step.

## Later database

Neon or another PostgreSQL host should provide `DATABASE_URL`. After the first start, `db.create_all()` still creates missing tables. The initial Flask-Migrate revision can create the current schema with `flask db upgrade` on a clean database. Add later revisions before a hosted schema change.

## Later frontend

The frontend is static HTML, CSS, and JavaScript. It can be served from any static host. The browser must be able to call the API origin. The current local default is `http://127.0.0.1:5000`. The local `?api=` override accepts only localhost URLs. A later hosted frontend needs a matching `CORS_ORIGINS` value and a config change.

CORS currently allows `http://127.0.0.1:8080` and `http://localhost:8080`, plus `CORS_ORIGINS`. Access tokens expire after 8 hours.

## Still unfinished

- Actual Render deploy
- Actual Neon database
- GitHub upload and GitHub Pages
- Production CORS origin for a real hosted frontend
- Confirmed Bir El Kassaa workflow rules
