# Technical architecture

Diagram draft: `diagrams/system-architecture.md`.

## Runtime shape

MarchéLink is a browser frontend plus a Flask JSON API. [C1] [C21] [C26]

### Local shape on `main` — implemented and verified in tests

- API: Flask app factory in `backend/app.py`, default `http://127.0.0.1:5000`. [C1] [R5]
- Frontend: static HTML/CSS/JS, local `python3 serve.py` on port 8080. [R5]
- Database default: SQLite file under `backend/instance/`. [C1] [C23]
- Swagger UI at `/apidocs`. [C1]
- `pytest tests` on `main`: 53 passed in this preparation. [T1]

`main` still documents local CORS origins `http://127.0.0.1:8080` and `http://localhost:8080`. [C13] [R5]

### Hosted shape on `feature/cloud-deployment` — implemented and verified at HTTP level

- Frontend: Cloudflare Pages, https://marchelink.pages.dev. Hosted `config.js` calls the Render API when the page is not local. [L1] [L7] [D1]
- API: Render service `marchelink-api`, https://marchelink-api-x5ai.onrender.com. Start command `bash start.sh`. [H1] [D2]
- Database: Neon Postgres project `marchelink`. [H3] [D3]
- Privacy and terms: public Pages URLs. [L2] [L3]

`main` does not contain the hosted `config.js` behaviour. Its `frontend/js/config.js` only allows localhost API overrides and defaults to `http://127.0.0.1:5000`. [C27]

## API modules on `main`

Registered blueprints: auth, OAuth, requests, admin, notifications, catalog, weather, holidays. [C1]

Live OpenAPI lists 27 paths, matching that surface. [L6]

| Area | Paths seen on the live spec [L6] |
| --- | --- |
| Status | `/` |
| Auth | `/api/auth/register`, `/login`, `/me`, Google start/callback/session/complete/link |
| Requests | create/list, get, cancel, request weather |
| Admin | list/get, approve, reject, assign, start, complete, buildings, holidays |
| Catalog | `/api/buildings`, `/api/habata` |
| Other | `/api/weather`, `/api/notifications`, mark read |

## Frontend routes on `main`

Hash routes in `frontend/js/app.js`: login, register, Google complete/role/link, dashboard, request list/new/detail, notifications, map, admin dashboard, admin requests, daily board, admin resources, admin map. [C26]

Admin routes redirect non-admins. [C26]

## Data and external calls

- SQLAlchemy models: User, LogisticsRequest, Notification, Building, Habata, OAuthLoginAttempt, OAuthPendingLogin. [C2]–[C7]
- Browser loads Leaflet and EOxCloudless tiles. [C29] [C30]
- API calls Open-Meteo and Nager.Date. No API key is used in those modules. [C16] [C17]

## Security controls that belong in the architecture chapter

- Secrets required at startup. [C13]
- JWT bearer authentication. [C1] [C14]
- Role check for admin routes. [C14]
- Disabled accounts rejected. [C14]
- Login and register rate limits, in memory, per IP. [C15]
- CORS allow-list, wildcard ignored. [C13]
- Google client secret stays on the server. [C12] [C24]

Details: `security-and-oauth.md`.

## Differences the architecture chapter must not blur

| Topic | `main` | Live deploy |
| --- | --- | --- |
| Deployed | Docs say no [R5] [C25] | Hosts answer [L1] [L4] |
| Frontend API origin | Localhost [C27] | Render origin on hosted pages [L7] |
| Postgres ping | Not in `main` `app.py` | `pool_pre_ping` on deploy branch [D7] |
| Privacy/terms | Not on `main` | Live on Pages [L2] [L3] |
| Stock | Absent [R4] | Absent [R4] |

## Unverified architecture points

- End-to-end Google login on the live hosts was not completed in this preparation. Start redirect was verified. [L9]
- Live weather through the deployed API was not re-checked; Open-Meteo returned 429 from this environment. [L16]
- Render free-plan sleep was not timed in this session. The limit is documented by Render. [S13]
- In-memory rate limits reset when a free Render instance restarts or spins down. That follows from the in-memory implementation and Render’s spin-down note. It was not load-tested here. [C15] [S13]
