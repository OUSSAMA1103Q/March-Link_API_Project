# MarchéLink database

The API stores data with SQLAlchemy. Local development uses SQLite. PostgreSQL is the intended hosted database, including Neon later.

## Local SQLite path

Default `DATABASE_URL`:

```text
sqlite:///marchelink.db
```

Flask-SQLAlchemy stores that relative file at `backend/instance/marchelink.db`. On startup the API creates `backend/instance/` if needed, then runs `db.create_all()`. A clean local start can still use `db.create_all()`. `flask run` does not require `flask db upgrade`.

The older example value `sqlite:///instance/marchelink.db` is rewritten to `sqlite:///marchelink.db` so it still lands in `backend/instance/`.

`create_all()` creates missing tables. It does not rewrite columns on tables that already exist.

## PostgreSQL

Set `DATABASE_URL` to a PostgreSQL URL, for example:

```text
postgresql://username:password@host:5432/marchelink
```

`psycopg2-binary` is already in `backend/requirements.txt`. If a host provides `postgres://` or `postgresql://`, the API rewrites the URL to `postgresql+psycopg2://` before connecting, because that is the installed driver.

The same models and `db.create_all()` path are used for SQLite and PostgreSQL.

## Migrations

Flask-Migrate is installed and `migrate.init_app(app, db)` runs. `backend/migrations/` contains the initial revision, the Google sign-in revision, and revision `c4e8a21b90f3` for sections, catalogue products, and stock.

Upgrade a populated database with `flask db upgrade`. The stock revision adds tables and nullable columns. It does not delete existing users or logistics requests. Downgrade back to `8f3c1a90b2d4` drops the new stock tables and columns.

A local start can still use `db.create_all()`. That is what `flask run` and `python app.py` do today. Use `flask db upgrade` from `backend/` when you want Alembic to create the current tables on a clean database that the app has not already created. A local start does not require `flask db upgrade`.

If tables already exist from `create_all()`, do not run the initial revision against that file unless the Alembic version table is already stamped. Later schema changes should add new revisions.

## Tables

### `users`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `full_name` | Required |
| `email` | Unique, indexed |
| `phone` | Optional |
| `password_hash` | Hash only; raw passwords are not stored |
| `google_sub` | Google subject from a verified ID token. Unique when set. Null until Google is linked |
| `role` | `buyer`, `seller`, or `admin` |
| `is_active` | Login refused when false |
| `created_at` | UTC timestamp |

### `logistics_requests`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `request_code` | Unique public code |
| `user_id` | Foreign key to `users.id` |
| `operation_type` | `bring` or `collect` |
| `product_name`, `quantity`, `unit` | Requested goods |
| `expected_date`, `preferred_time_slot` | User preference |
| `vehicle_plate`, `vehicle_type` | Optional |
| `assigned_date`, `assigned_time_slot` | Admin schedule |
| `assigned_location` | Location or container; catalog assign stores a placeholder building label here |
| `assigned_habata_team` | Handling team; market meaning still unconfirmed |
| `assigned_building_id` | Optional foreign key to `buildings.id` |
| `assigned_habata_id` | Optional foreign key to `habata_teams.id` |
| `product_id` | Optional catalogue product. Stock moves only when this is set |
| `section_id` | Optional section copied from the catalogue product |
| `stock_state` | `reserved`, `received`, `issued`, or `released` when a stock movement has been applied |
| `status` | Workflow status, indexed |
| `admin_notes`, `rejection_reason` | Admin text |
| `created_at`, `updated_at` | UTC timestamps |

### `buildings`

Placeholder catalog. Numbers and coordinates are not official Bir El Kassaa data.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `name` | Display name |
| `phone` | Placeholder phone |
| `building` | Unique placeholder number such as `P-01` |
| `available` | False while a scheduled or in-progress request holds the building |
| `latitude`, `longitude` | Editable placeholder map position |
| `is_placeholder` | True for seeded rows |
| `section_id` | Optional foreign key to `market_sections.id` |

### `habata_teams`

Fake handling-team catalog. Names and phones are not real contacts.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `name` | Fake team name |
| `phone` | Fake phone |
| `building` | Placeholder building number |
| `building_id` | Optional foreign key to `buildings.id` |
| `available` | Admin on-duty flag. Assignment no longer flips this for a single job |
| `is_fake` | True for seeded rows |
| `max_concurrent_jobs` | Optional concurrent-job cap. Null means no invented one-job limit |

### `oauth_login_attempts`

Short-lived Google authorization requests. Stores `state`, `nonce`, and the PKCE `code_verifier`.

### `oauth_pending_logins`

One-time tickets after a verified Google ID token. Used when the person must choose a role, prove an existing password, or finish a linked sign-in.

### `market_sections`

Configurable sections such as fruit/vegetables and fish. `rules_json` stores admin-edited rules. Seed data does not invent hours, cold storage, or capacity.

### `catalog_units` and `products`

Units and catalogue products. Each product belongs to one section.

### `stock_balances`, `stock_reservations`, `stock_reservation_lines`, `stock_movements`

Physical and reserved quantity per product and building. `building_id` null means unassigned market stock. Movements are append-only and keyed by `idempotency_key`.

### `notifications`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `user_id` | Foreign key to `users.id`, indexed |
| `request_id` | Foreign key to `logistics_requests.id`, indexed |
| `message` | API-generated text |
| `is_read` | Starts false |
| `created_at` | UTC timestamp |

## Relationships

- One user has many logistics requests.
- One user has many notifications.
- One logistics request has many notifications.
- One logistics request may point at one building and one habata team.
- One building may be the home building of many habata teams.
