# MarchéLink presentation facts

Facts for this branch: `cursor/stock-dashboard-d7ac`. Starting documentation head: `fcd04fced3f0092aa13f02a0adb2ad6f098757f4`. API version in code: `0.4.0`.

Unconfirmed Bir El Kassaa market rules are marked as **assumptions**.

The live Render API account was suspended. Live checks were not completed. That includes the live API, live Swagger, the hosted database, Cloudflare Pages live rechecks for this branch, and live Google sign-in.

No secret values are recorded here.

## Features

- Email and password register and login for `buyer` and `seller`. Public admin registration is refused.
- Google sign-in with authorization code, PKCE S256, state, nonce, and ID-token checks. A new Google user must choose buyer or seller. An existing password account is linked only after that account password is proved.
- JWT sessions that expire after 8 hours.
- Logistics requests for `bring` or `collect`. Optional catalogue `product_id`. Status starts as `submitted`.
- Admin review: approve, reject with a reason, assign date, time slot, placeholder building, and fake habata team, then start and complete.
- Owner cancel only while the request is still `submitted`.
- Schedule conflict when two scheduled requests share date, time slot, and a set location.
- In-app notifications for the request owner. No email, SMS, or push.
- Placeholder map of buildings `P-01` to `P-06` on Leaflet with EOxCloudless satellite tiles.
- Open-Meteo forecast for a visit date. Failure or an out-of-window date returns a clear unavailable message and does not block the workflow.
- Tunisian public holiday warning from Nager.Date. Scheduling stays allowed. The warning does not claim the market is closed.
- Configurable market sections, seeded as fruit/vegetables and fish. Catalogue units and products. Seeded units: `kg`, `crate`, `box`, `tonne`.
- Admin-only stock: physical, reserved, available, expected incoming, adjustments, and movement history.
- Admin intelligence and shortage alerts. Admin overview and daily board with Chart.js. Empty overview status chart shows `No requests yet.`
- Buyers and sellers can list catalogue names and units. They cannot read stock quantities or open admin stock APIs.
- Local Docker Compose for the API and frontend. Optional local PostgreSQL overlay.

Local checks on this branch passed register and login, roles, the Google start and callback error path, request lifecycle, building and habata assignment, stock and PostgreSQL concurrency, notifications, map, weather, and holidays. Full Google account login was not tested. `pytest tests` passed 68 tests. A local Postman/Newman run passed 82 requests and 82 assertions. Local Docker Compose started the API and frontend.

## Architecture

- Static browser frontend in `frontend/`, default local address `http://127.0.0.1:8080`.
- Flask JSON API in `backend/`, default local address `http://127.0.0.1:5000`. Swagger at `/apidocs`.
- SQLAlchemy models, Flask-JWT-Extended, Flask-CORS, Flasgger, Authlib.
- Local start: `db.create_all()`, plus column helpers for older SQLite files.
- Hosted-style start prepared as Gunicorn on `0.0.0.0:$PORT`. This branch was not deployed in this documentation update.
- On this branch, `frontend/js/config.js` calls `http://127.0.0.1:5000` and accepts `?api=` only for localhost URLs.
- Leaflet is loaded from unpkg. Chart.js is vendored in `frontend/js/vendor/chart.umd.min.js`.
- Stock lives in the same database as requests. There is no external inventory API.

Details: `docs/architecture.md`.

## Database choices

- SQLite is the default local database: `backend/instance/marchelink.db`.
- PostgreSQL is supported locally and is the intended hosted database. The driver is `psycopg2-binary`. `postgres://` and `postgresql://` URLs are rewritten to `postgresql+psycopg2://`.
- PostgreSQL row locks are used for stock concurrency. SQLite is not treated as proof of locking.
- Flask-Migrate revisions: `6970560f62ae`, `8f3c1a90b2d4`, `c4e8a21b90f3`.
- Local `flask run` can still create tables with `db.create_all()`. Hosted or populated upgrades should use `flask db upgrade`.

Details: `docs/database.md` and `docs/stock.md`.

## External APIs

| Service | Use | Key |
| --- | --- | --- |
| Google OAuth 2.0 / OpenID Connect | Sign-in start, code exchange, JWKS ID-token check | Client ID and secret from environment only |
| Open-Meteo | Daily forecast at the approximate Bir El Kassaa center, timezone Africa/Tunis | No API key |
| Nager.Date | Tunisian public holiday list | No API key |
| EOxCloudless | Satellite map tiles | No API key |
| unpkg | Leaflet CSS and JavaScript | Public CDN |

Weather and holiday calls stay on the backend. The browser loads map tiles and Leaflet. Inventory is not imported from an outside catalogue.

The Google client secret is not sent to the browser. A completed live Google login was not tested.

## Security

Current code on this branch:

- `SECRET_KEY` and `JWT_SECRET_KEY` must be set. Missing, blank, or known development defaults refuse startup.
- Passwords are stored as hashes. Raw passwords are not stored.
- Access tokens expire after 8 hours.
- CORS allow-list. Wildcard origins are ignored.
- Login and register: 20 attempts per IP per 15 minutes, in process memory.
- Role checks on admin routes. Disabled accounts are refused on authenticated routes.
- Frontend HTML escaping. Debug mode off. Docker and Procfile start Gunicorn.

Two security review results failed:

1. **Historical development secret fallbacks in old commits.** Older commits of `backend/app.py` contained development signing-secret fallbacks. Those values are not repeated here. Current stock-branch code does not contain those fallbacks. `backend/security_config.py` refuses a known development default.
2. **pip-audit findings.** `pip-audit` against `backend/requirements.txt` reported 15 unique advisory IDs in flask 3.0.3, flask-cors 4.0.1, python-dotenv 1.0.1, requests 2.32.3, and werkzeug 3.0.3. Nothing was upgraded.

A documented local test database password also appears in test files. That value is a local test default, not a hosted credential, and it is not repeated here.

## Limitations

- The live Render API account was suspended. Live checks were not completed.
- This stock-dashboard branch was verified locally. It was not deployed in this documentation update.
- Full Google account login was not tested. The local Google start redirect was observed with a dummy client that is not a real Google credential.
- Market workflow, habata meaning, building numbers, map positions, hours, cold storage, and habata capacity were not confirmed with Bir El Kassaa.
- Free-text requests do not move stock until they have a catalogue `product_id`.
- Reject and cancel still apply only while a request is `submitted`. Collect reservation happens at approval, so those two actions usually have nothing to release.
- Overview `today` on `GET /api/admin/overview` uses UTC. The frontend daily board and overview board list use the Africa/Tunis date.
- Rate-limit counters live in one process memory.
- Stock and movement pages show page counts. They do not yet add next/previous buttons.
- Stock adjustment on the Stock page asks for a product id rather than a product picker.
- `PROJECT_STATUS.md` and `docs/deployment.md` still contain older branch and deploy wording. This file, the README, architecture notes, and database notes describe the current code.
- Email, SMS, payments, and trading stay outside this MVP.

## Assumptions

These are student implementation rules. They are not confirmed market rules.

- Buyers and sellers submit requests. An admin reviews, assigns, starts, and completes.
- “Habata” means a handling team in this MVP. Names and phones are fake.
- Building numbers `P-01` to `P-06` and map positions are placeholders. The map center is approximate.
- A building is exclusive while a scheduled or in-progress request holds it.
- Habata occupancy is workload-based. `available` is an on-duty flag. Null `max_concurrent_jobs` does not invent a one-job cap.
- Two scheduled requests cannot share date, time slot, and a set location.
- Status `under_review` exists on the model and is unused.
- Holiday dates warn and do not block. Closure of Bir El Kassaa on a public holiday is not confirmed.
- Weather failure does not block the workflow.
- Stock moves only for catalogue-linked requests.
- Bring completion increases physical stock at the assigned building, or at unassigned market stock when no building was assigned.
- Collect approval reserves available stock. Collect completion decreases physical and reserved stock.
- Expected incoming / expected supply counts catalogue bring requests that are approved, scheduled, or in progress.
- Shortage = `max(0, open collect demand - available - expected supply)`.
- Demand counts catalogue collect requests that are submitted, approved, scheduled, or in progress.
- Supply counts completed catalogue bring quantity.
- Section seed labels are fruit/vegetables and fish. Rules JSON starts configurable and empty of hours or capacity.
- Mandataire is a market actor, not a login role.
- Notifications are in-app records for the request owner only.

## Future work

- Confirm workflow, habata, buildings, hours, stock, and holiday closure rules with the market.
- Restore the suspended live Render API, then complete live API, Swagger, database, Pages, and Google sign-in checks.
- Review and, if accepted, merge or deploy this branch. This documentation update does not merge, open a pull request, or deploy.
- Upgrade packages named by pip-audit.
- Keep new commits free of signing-secret fallbacks. Old commits already contain historical fallbacks.
- Add later Alembic revisions if the hosted schema changes.
- Align overview “today” on the API with the Africa/Tunis date used by the frontend, if that mismatch matters for operations.
- Add remaining admin UI details: product picker for stock adjustment, and next/previous pagination.
- Replace in-memory rate limits if more than one API process is used.
- Consider hosted CORS origins and frontend API configuration when this branch is later published. Current branch frontend code is localhost-only.
