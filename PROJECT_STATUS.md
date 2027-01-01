# MarchéLink project status

Student MVP for wholesale-market logistics coordination at Bir El Kassaa. Workflow rules remain assumptions until the market confirms them.

## Done

- Flask API with JWT, Swagger, buyer/seller/admin roles
- Google sign-in with authorization code, PKCE, and ID-token verification
- Logistics requests, admin review, schedule assignment, start, complete, cancel
- Schedule conflict check for date, time slot, and location
- Admin building and habata catalog, with placeholder buildings and fake habata data
- Leaflet map of numbered placeholder buildings on EOxCloudless satellite tiles
- Open-Meteo forecast for the visit date
- Tunisian public holiday warning on admin scheduling, without blocking the assign
- In-app notifications
- Postman collection in `api-tests/`, with empty passwords
- Browser frontend that calls the live API
- Configurable sections, product catalogue, admin stock, movement history, and shortage intelligence
- Habata workload without a hardcoded one-job cap
- SQLite local development with `db.create_all()` on startup
- Initial Flask-Migrate revision for the current schema; local start can still use `create_all()`
- Docker files for a local API container
- Deployment **configuration** and environment variable names for a later host

## Local run

- API: `http://127.0.0.1:5000`
- Swagger: `http://127.0.0.1:5000/apidocs`
- Frontend: `http://127.0.0.1:8080`

See `README.md` for commands.

## GitHub

The code is on GitHub at `OUSSAMA1103Q/March-Link_API_Project`, branch `feature/remaining-gaps`. `main` is unchanged. Nothing from this branch is merged.

## Not done

- No Render deploy
- No Neon or other hosted PostgreSQL
- No GitHub Pages publish
- Later Flask-Migrate revisions after the initial schema, if the hosted schema changes
- Market rules, including habata, building numbers, and map positions, still need validation
- Email, SMS, payments, and trading stay outside this MVP

## Secrets

`backend/.env` is local only. It must stay out of git and out of any downloadable package. `backend/.env.example` keeps secret fields blank.
