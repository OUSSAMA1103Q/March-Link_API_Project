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
- SQLite local development with `db.create_all()` on startup
- Initial Flask-Migrate revision for the current schema; local start can still use `create_all()`
- Docker files for a local API container
- Host settings for Neon PostgreSQL, the Render API, and the Cloudflare Pages frontend

## Local run

- API: `http://127.0.0.1:5000`
- Swagger: `http://127.0.0.1:5000/apidocs`
- Frontend: `http://127.0.0.1:8080`

## Hosted run

- API: `https://marchelink-api-x5ai.onrender.com`
- Swagger: `https://marchelink-api-x5ai.onrender.com/apidocs`
- Frontend: `https://marchelink.pages.dev`
- Database: Neon PostgreSQL project `marchelink`

See `README.md` for commands.

## GitHub

The code is on GitHub at `OUSSAMA1103Q/March-Link_API_Project`. Deploy configuration lives on `feature/cloud-deployment`. That branch is not merged into `main`.

## Not done

- Production Google sign-in, until a production redirect URI and client credentials are set on Render
- Later Flask-Migrate revisions after the current schema, if the hosted schema changes
- Market rules, including habata, building numbers, and map positions, still need validation
- Email, SMS, payments, and trading stay outside this MVP

## Secrets

`backend/.env` is local only. It must stay out of git and out of any downloadable package. `backend/.env.example` keeps secret fields blank.
