# MarchéLink – Wholesale Market Logistics Coordination API

Initial target: Bir El Kassaa Wholesale Market, Tunisia

This README describes the code on `cursor/stock-dashboard-d7ac`. Workflow, habata, building numbers, stock rules, and market hours are student **assumptions**. They are not confirmed Bir El Kassaa rules.

The live Render API account was suspended. Live checks against that host, the hosted database, Cloudflare Pages, and live Google sign-in were not completed for this documentation update.

## Quick Start

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Fill SECRET_KEY and JWT_SECRET_KEY with your own local values.
# For Google sign-in, also set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.
# Leave those values out of git. See docs/oauth.md.
# The API needs its own local secrets. It will not start if either value is missing or blank.
# SQLite is the default local database. Edit DATABASE_URL only if you use PostgreSQL.
```

From the repository root you can also run `pip install -r requirements.txt`.

Start the API from the `backend` folder:

```bash
flask run
```

On startup the API creates `backend/instance/` if needed, then creates missing tables with `db.create_all()`. The default SQLite file is `backend/instance/marchelink.db`. That is the local SQLite path. A clean local start can still use `db.create_all()`; `flask run` does not require `flask db upgrade`.

If an older SQLite file already has the earlier tables, startup also runs `ensure_assignment_columns()`, `ensure_google_oauth_columns()`, and `ensure_stock_columns()` so the new columns exist. `create_all()` creates missing tables; it does not rewrite columns on tables that already exist.

`backend/migrations/` holds three Flask-Migrate revisions:

- `6970560f62ae` initial schema
- `8f3c1a90b2d4` Google sign-in columns and OAuth tables
- `c4e8a21b90f3` market sections, catalogue, and stock

On a clean database that the app has not already created, from `backend/`:

```bash
flask db upgrade
```

If the API has already started once, `create_all()` has already created the tables. Keep using `db.create_all()` for ordinary local SQLite starts. If tables already exist from `create_all()`, do not run the initial revision against that file unless the Alembic version table is already stamped.

- API base: `http://127.0.0.1:5000`
- Swagger docs: `http://127.0.0.1:5000/apidocs`

`python app.py` starts the API without the interactive debugger. Prefer `flask run` for local work.

## Security settings for local runs

- Set `SECRET_KEY` and `JWT_SECRET_KEY` in `backend/.env` to your own values. The process refuses to start, and login refuses to issue tokens, when either value is missing, blank, or still a known development default.
- Access tokens expire after **8 hours**. After that, the API returns 401 and the frontend treats the session as signed out.
- CORS allows the local frontend origins `http://127.0.0.1:8080` and `http://localhost:8080`. Set `CORS_ORIGINS` to a comma-separated list when a later host needs another origin. The API does not allow every origin. A `*` value in `CORS_ORIGINS` is ignored.
- Login and register are limited to **20 attempts per IP per 15 minutes**. That is enough for one Postman collection run, including a few failed logins, and it slows rapid repeated guessing. Extra attempts return 429. Those counters live in process memory. On Vercel they are not shared across serverless instances.
- Register requires a password of at least 8 characters, a basic email format, string fields, and lengths that match the stored models. A logistics request quantity must be a finite number greater than 0. Invalid input returns 400.
- A disabled account cannot use authenticated routes, including `/api/auth/me`, logistics requests, notifications, buildings, weather, and holidays.
- Startup admin seed creates or updates an account only when that email is unused or already an admin. It does not promote a buyer or seller, and it does not replace that person's password.

Security review notes for this branch, without secret values:

- Historical development signing-secret fallbacks exist in older commits. Current `backend/security_config.py` refuses a missing, blank, or known development default.
- `pip-audit` against `backend/requirements.txt` reported advisory findings in flask, flask-cors, python-dotenv, requests, and werkzeug. Those packages were not upgraded in this documentation update.

## Feature tests

From the repository root, after installing backend requirements:

```bash
pip install pytest
pytest tests
```

These tests cover placeholder building and fake habata assignment, map catalog fields, Open-Meteo weather handling, the security checks for secrets, token expiry, CORS, rate limits, disabled accounts, admin seed, and input validation, plus the generic register message, `flask db upgrade` on a clean SQLite database, populated migration checks, stock movements, habata workload, and the Google OAuth checks for state, PKCE, ID tokens, admin refusal, and account linking.

On this branch, `pytest tests` passed 68 tests when local PostgreSQL 16 was available. PostgreSQL concurrency tests need a local database. Override the test URL with `POSTGRES_TEST_URL`. SQLite tests do not prove row locking. They do not replace the Postman collection in `api-tests/`. That collection expects `Unable to complete registration` for a duplicate register. Passwords in the committed environment are empty. `postman/` stays gitignored for extra local copies. A local Newman run of the collection passed 82 requests and 82 assertions.

## Local admin account

Public registration cannot create an admin. For local testing, seed one from the environment. No default admin password is stored in source.

```bash
# In backend/.env, set your own values:
# ADMIN_EMAIL=admin@example.com
# ADMIN_PASSWORD=choose-a-local-password
# ADMIN_FULL_NAME=Local Admin

flask seed-admin
```

If `ADMIN_EMAIL` and `ADMIN_PASSWORD` are both set, startup also creates or updates that admin when the email is unused or already an admin. Password must be at least 8 characters. The seed will not promote a buyer or seller who already uses that email.

Keep `backend/.env` private. It is gitignored and must stay out of any downloadable package. `backend/.env.example` leaves secrets blank.

## Current Status

- User registration, login, and `/me` endpoint
- Sign in with Google using the authorization-code flow, PKCE, and ID-token checks. See `docs/oauth.md`
- Public registration accepts only `buyer` or `seller`; `admin` is rejected
- Create, list, and get logistics requests (authenticated; admins can read any request). A request may carry an optional catalogue `product_id`
- JWT authentication with an 8-hour access-token expiry
- Admin-only routes return 403 for buyer and seller accounts
- Admin review: list all requests, approve, reject with a reason, assign schedule and resources
- Admin-only building and habata assignment from a catalog. Placeholder buildings and fake habata names/phones are seeded on startup
- Unavailable buildings cannot be assigned. Buildings stay exclusive while a scheduled or in-progress request holds them. Completing a request frees the held building
- Habata availability is workload-based. The `available` flag is an admin on-duty switch. A null `max_concurrent_jobs` does not invent a one-job cap. Off-duty teams, and teams that have reached a configured cap, return 409
- Map of Bir El Kassaa with numbered placeholder buildings, using EOxCloudless satellite tiles and Leaflet
- Open-Meteo forecast for the visit date, shown to the admin and the request owner
- Tunisian public holiday warning from Nager.Date when an admin chooses a holiday date. Scheduling is not blocked
- Admin status updates: scheduled → in_progress → completed
- Request owner can cancel a request only while it is still submitted
- Schedule conflict: two scheduled requests cannot share the same date, time slot, and location when a location is set (409)
- In-app notifications when a request is approved, rejected, scheduled, started, completed, or cancelled
- Authenticated list of the current user's notifications, and mark one as read
- Configurable market sections, a product catalogue, and admin-only stock, movements, intelligence, overview, and daily board
- Buyers and sellers can list catalogue names and units. They cannot read stock quantities
- Swagger documentation, including admin, cancel, notification, catalog, weather, holiday, catalogue, stock, and intelligence endpoints. API version remains `0.4.0`
- Automated feature tests under `tests/` for catalog assignment, map data, weather, holiday warnings, security checks, stock movements, and PostgreSQL concurrency
- Browser frontend in `frontend/`, served locally and calling this API. Chart.js is served from `frontend/js/vendor/chart.umd.min.js`
- Local Docker files for the API and frontend
- Deployment configuration prepared in `Procfile` and `render.yaml`

See `PROJECT_STATUS.md` for an older status snapshot. This README and `docs/presentation-facts.md` are the current description of this branch.

Local verification on this branch used `http://127.0.0.1:5000` and `http://127.0.0.1:8080`. The live Render API account was suspended, so live checks were not completed.

## Admin endpoints

All routes require a JWT with role `admin`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/admin/requests` | List all logistics requests; optional `?status=` filter |
| GET | `/api/admin/requests/<id>` | Get any request |
| POST | `/api/admin/requests/<id>/approve` | Approve a submitted request. An optional `product_id` can link the catalogue. A catalogue collect request reserves available stock. Shortage returns 409 and the request stays `submitted` |
| POST | `/api/admin/requests/<id>/reject` | Reject a submitted request; body requires `reason`. A held collect reservation is released once |
| POST | `/api/admin/requests/<id>/assign` | Assign date, time slot, and either catalog `building_id` / `habata_id` or the older free-text location and habata strings. Returns 409 if another scheduled request already uses the same date, time slot, and location, if the chosen building is unavailable, or if the habata team is off duty or at its configured cap |
| POST | `/api/admin/requests/<id>/start` | Move a `scheduled` request to `in_progress` |
| POST | `/api/admin/requests/<id>/complete` | Move an `in_progress` request to `completed` and free any held catalog building. Habata workload falls because the request is no longer scheduled or in progress. Catalogue-linked bring completion increases stock. Catalogue-linked collect completion decreases physical and reserved stock |
| GET | `/api/admin/buildings` | List placeholder buildings, positions, and availability |
| PATCH | `/api/admin/buildings/<id>` | Associate a placeholder building with a market section, or clear that link |
| GET | `/api/admin/holidays?date=YYYY-MM-DD` | Warn when the date is a Tunisian public holiday. Does not block scheduling |
| GET/POST | `/api/admin/sections` | List or create configurable market sections |
| PATCH | `/api/admin/sections/<id>` | Update a section and its JSON rules |
| GET/POST | `/api/admin/products` | List or create catalogue products. List supports `section_id`, `page`, and `per_page` |
| PATCH | `/api/admin/products/<id>` | Update a catalogue product |
| GET/POST | `/api/admin/units` | List or add catalogue units |
| GET | `/api/admin/stock` | Stock at product, building, section, or market level |
| POST | `/api/admin/stock/adjust` | Admin physical-stock adjustment that cannot go negative or below reserved quantity |
| GET | `/api/admin/stock/movements` | Movement history with filters and pagination |
| GET | `/api/admin/intelligence` | Supply, demand, stock, expected supply, and shortage |
| GET | `/api/admin/intelligence/alerts` | Shortage alerts |
| GET | `/api/admin/overview` | Live overview figures for the admin dashboard. The `today` date on this endpoint uses UTC |
| GET | `/api/admin/board?date=YYYY-MM-DD` | Daily board figures, habata workload, and that day's movements |
| GET | `/api/admin/habata` | Habata workload and optional concurrent-job cap |
| PATCH | `/api/admin/habata/<id>` | Update the habata on-duty flag or concurrent-job cap |

## Building, habata, map, and weather endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/buildings` | Authenticated list of placeholder buildings with number, position, and availability |
| GET | `/api/habata` | Admin-only list of fake habata teams, on-duty flag, workload, and optional cap |
| GET | `/api/requests/<id>/weather` | Owner or admin forecast for the assigned date, or the expected date if none is assigned |
| GET | `/api/weather?date=YYYY-MM-DD` | Authenticated forecast for one date |
| GET | `/api/products` | Authenticated catalogue names and units, without stock quantities |
| GET | `/api/sections` | Authenticated active section list, without stock quantities |

Compatibility rule for existing clients: `POST /api/admin/requests/<id>/assign` still accepts `assigned_location` and `assigned_habata_team` as free text. Catalog occupancy applies only when `building_id` or `habata_id` is sent.

Placeholder and fake-data assumption: building numbers `P-01` to `P-06`, their map positions, and habata names/phones are editable student placeholders. They are not official Bir El Kassaa buildings, positions, or contacts. The map opens on an approximate Bir El Kassaa center, not an official building position.

## Request cancel

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/requests/<id>/cancel` | Owner cancels a `submitted` request. Other users receive 404. Later statuses return 400. A held collect reservation is released once |

## Notification endpoints

All routes require a JWT. Each user can list and mark only their own notifications.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/notifications` | List the current user's notifications, newest first |
| POST | `/api/notifications/<id>/read` | Mark one of the current user's notifications as read |

A notification stores `user_id`, `request_id`, `message`, `is_read`, and `created_at`.

## Workflow assumptions (MVP)

These rules are **assumptions** for the student MVP. They are not confirmed Bir El Kassaa market rules. Who submits requests, who assigns slots, and what "habata" means still need validation with the market.

1. Public users may register only as `buyer` or `seller`.
2. New logistics requests start as `submitted`.
3. A `submitted` request can be approved (`approved`) or rejected (`rejected`).
4. Rejection requires a reason, stored in `rejection_reason`.
5. An `approved` request can be scheduled when `assigned_date` and `assigned_time_slot` are set. Location or container (`assigned_location`) and habata team (`assigned_habata_team`) can be assigned in the same call.
6. After a successful assign, status becomes `scheduled`.
7. A `rejected` request cannot be scheduled.
8. Existing model status names are kept: `submitted`, `under_review`, `approved`, `scheduled`, `in_progress`, `completed`, `rejected`, `cancelled`. This MVP does not use `under_review`.
9. Buyer and seller accounts can still create and list their own requests, matching the starter API.
10. An admin can move a `scheduled` request to `in_progress`, then to `completed`. A buyer or seller cannot. A `rejected` or `cancelled` request cannot enter those states. Completing also requires the request to already be `in_progress`.
11. The request owner can cancel only while the request is still `submitted`. Cancel sets status to `cancelled`.
12. Two `scheduled` requests cannot share the same `assigned_date`, `assigned_time_slot`, and `assigned_location` when a location is set. Assign returns 409 on that conflict. Requests without a location are not checked for this uniqueness. A request that is no longer `scheduled` is not treated as occupying the slot.
13. Date, time slot, and location are compared after trimming whitespace. An empty location is treated as unset.
14. Buyers and sellers do not choose a building or habata team. An admin assigns those from availability. This assignment rule is still a student assumption.
15. A catalog building is held from assign until the request is completed. Completing frees the building. Re-assigning to a different building frees the previous building. A habata team is not held as a one-job lock. Workload counts scheduled and in-progress assignments. `available` is an admin on-duty flag. A null `max_concurrent_jobs` does not invent a one-job limit. These hold and workload rules are student assumptions.
16. Existing free-text assign payloads remain valid so older clients keep working. Catalog checks run only when `building_id` or `habata_id` is present.
17. Building numbers and map positions are placeholders. Habata names and phone numbers are fake. None of these values were confirmed with the market.
18. Weather comes from Open-Meteo for the scheduled date when one exists, otherwise the expected date. If Open-Meteo fails or the date is outside the forecast window, the API returns a clear unavailable message and the rest of the workflow continues.
19. When an admin chooses a Tunisian public holiday, the API and admin form warn and name the holiday. Scheduling is still allowed. This warning does not claim that Bir El Kassaa is closed. That market rule is not confirmed.
20. If the public holiday calendar cannot be loaded, the admin sees a clear message and scheduling still works.
21. Stock moves only when a request has a catalogue `product_id`. Bring completion increases stock. Collect approval reserves stock. Collect completion decreases it. Insufficient stock blocks collect approval. These stock rules are student implementation assumptions.
22. Habata workload counts scheduled and in-progress jobs. A null `max_concurrent_jobs` does not invent a one-job limit. Buildings stay exclusive while held.
23. Mandataire is documented as a market actor. It is not a login role.
24. Section hours, fish-market hours, cold storage, and habata capacity are configurable. This extension does not invent those Bir El Kassaa rules.

## Notification assumptions (MVP)

These notification rules are also **assumptions**. They are not confirmed market communication rules.

1. Notifications are in-app records only. Email, SMS, and push are out of scope.
2. A notification is created only after a successful admin approve, reject, schedule (assign), start, or complete, and after a successful owner cancel. Failed actions do not create a notification.
3. The recipient is the logistics request owner (`user_id` on the request).
4. Re-assigning an already `scheduled` request creates another notification, matching the existing assign endpoint, which allows schedule updates.
5. Notification text is generated by the API. For rejection, the stored message includes the rejection reason. For scheduling, it includes the assigned date and time slot, plus location, building number, and habata team when those fields are set.
6. New notifications start unread (`is_read` is false).
7. `POST /api/notifications/<id>/read` is idempotent: marking an already-read notification succeeds.
8. A user who tries to mark another user's notification as read receives 404, matching the existing request-read rule that hides another user's resource.
9. Admins see only their own notifications through `/api/notifications`. There is no admin inbox of every user's notices in this slice.
10. Tables are created with `db.create_all()` on startup so SQLite local runs still work. `create_all()` creates missing tables; it does not rewrite existing tables. Flask-Migrate revisions can also create or upgrade the current schema with `flask db upgrade`.

## Frontend

The browser app lives in `frontend/`. It calls the real API. It does not use hardcoded demonstration records. On this branch, `frontend/js/config.js` defaults to `http://127.0.0.1:5000` and the `?api=` override accepts only localhost URLs.

Start the API on port 5000, then:

```bash
cd frontend
python3 serve.py
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Buyers and sellers register on that page. A local admin must be seeded from `backend/.env` as described above.

If the API is not on port 5000:

```text
http://127.0.0.1:8080/?api=http://127.0.0.1:5000
```

The `?api=` override accepts only `http://127.0.0.1` or `http://localhost` URLs.

Admin pages include Overview, Stock, Intelligence, Catalogue, Daily board, and Buildings. When overview status counts are all zero, the status card shows `No requests yet.` The daily board and the overview board list use the Africa/Tunis date. `GET /api/admin/overview` uses a UTC `today` value.

## Docker local run

Docker is for a local container run. It does not deploy the app.

```bash
cp backend/.env.example backend/.env
# Fill SECRET_KEY and JWT_SECRET_KEY. The default SQLite URL can stay
# DATABASE_URL=sqlite:///marchelink.db
# Inside the container that file is stored at /app/instance/marchelink.db.
# For Google sign-in, set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in backend/.env.
# Compose passes that file into the API container at runtime. The image does not contain it.

docker compose up --build
```

Then open:

- API: [http://127.0.0.1:5000](http://127.0.0.1:5000)
- Frontend: [http://127.0.0.1:8080](http://127.0.0.1:8080)

The frontend container serves the static files. The page still calls the API at `http://127.0.0.1:5000` from the browser.

Without Compose, the API image alone:

```bash
cd backend
docker build -t marchelink-api .
docker run --rm -p 5000:5000 --env-file .env marchelink-api
```

Then start the frontend on the host with `python3 serve.py` from `frontend/`.

A local Compose run of this branch started the API and frontend. `GET /` returned version `0.4.0`, and `GET /apidocs/` returned 200.

## PostgreSQL locally

Set `DATABASE_URL` in `backend/.env` to a PostgreSQL URL and start the API as usual. `psycopg2-binary` is already listed in `backend/requirements.txt`. PostgreSQL is required for the row-lock concurrency claims. SQLite covers the business rules.

Optional local Compose Postgres:

```bash
export POSTGRES_PASSWORD='choose-a-local-password'
docker compose -f docker-compose.yml -f docker-compose.postgres.yml up --build
```

Then set `DATABASE_URL` in `backend/.env` to `postgresql://marchelink:choose-a-local-password@db:5432/marchelink`. Do not commit the password.

## Database and diagrams

- Database notes: `docs/database.md`
- Architecture: `docs/architecture.md`
- Class diagram: `docs/class-diagram.md`
- Later deploy names: `docs/deployment.md`
- Google sign-in: `docs/oauth.md`
- Stock, catalogue, and intelligence: `docs/stock.md`
- Presentation facts: `docs/presentation-facts.md`

## Deployment preparation

`backend/vercel.json`, `backend/.python-version`, and `docs/deployment.md` name the Vercel Hobby settings for the Flask API. Secret values are not stored in those files. This branch prepares that host. It does not deploy Vercel, Cloudflare Pages, or Neon.

The frontend stays on Cloudflare Pages. Hosted pages call `https://march-link-api-project.vercel.app` through `HOSTED_API_BASE` in `frontend/js/config.js`. Local pages still call `http://127.0.0.1:5000`.

On Vercel the API uses the Neon pooled `DATABASE_URL`, refuses SQLite, and does not run migrations on cold start. The owner backs up Neon, then runs `flask db upgrade` as a separate step. Login and register rate limits stay in process memory and are not shared across serverless instances.

Environment variable names for an API host:

- `SECRET_KEY`
- `JWT_SECRET_KEY`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `FRONTEND_URL`
- `CORS_ORIGINS`
- `DATABASE_URL`
- `ADMIN_EMAIL`
- `ADMIN_PASSWORD`
- `ADMIN_FULL_NAME`
- `FLASK_APP`
- `PORT`

## Next Steps

- Validate the review, scheduling, building, habata, map positions, status, cancel, stock, and notification workflow with the market
- Resume or otherwise restore the suspended live Render API before any live recheck
- Upgrade packages named by the pip-audit findings
- Keep historical signing-secret fallbacks out of any new commit, and treat old commits as already published history
- Add later Flask-Migrate revisions when the hosted schema changes
- Publish this branch only after review

## Project Structure

```
frontend/
├── index.html
├── css/app.css
├── js/
│   ├── html.js
│   ├── config.js
│   ├── api.js
│   ├── map.js
│   ├── app.js
│   └── vendor/chart.umd.min.js
├── serve.py
└── README.md
backend/
├── models/
│   ├── user.py
│   ├── logistics_request.py
│   ├── notification.py
│   ├── building.py
│   ├── habata.py
│   ├── oauth_login.py
│   ├── market_section.py
│   ├── product.py
│   └── stock.py
├── resources/
│   ├── auth.py
│   ├── oauth.py
│   ├── requests.py
│   ├── admin.py
│   ├── notifications.py
│   ├── catalog.py
│   ├── weather.py
│   ├── holidays.py
│   └── inventory.py
├── instance/
│   └── .gitkeep
├── migrations/
├── assignment.py
├── auth_utils.py
├── holidays.py
├── intelligence.py
├── notify_utils.py
├── oauth_google.py
├── pagination.py
├── qty.py
├── rate_limit.py
├── schema_utils.py
├── security_config.py
├── seed_admin.py
├── seed_resources.py
├── stock_service.py
├── validation.py
├── weather.py
├── app.py
├── db.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
└── .env.example
api-tests/
├── MarcheLink.postman_collection.json
├── MarcheLink.local.postman_environment.json
└── README.md
docs/
├── architecture.md
├── class-diagram.md
├── database.md
├── deployment.md
├── oauth.md
├── presentation-facts.md
└── stock.md
tests/
docker-compose.yml
docker-compose.postgres.yml
Procfile
render.yaml
requirements.txt
PROJECT_STATUS.md
```
