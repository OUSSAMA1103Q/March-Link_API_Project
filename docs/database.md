# MarchéLink database

The API stores data with SQLAlchemy. Local development uses SQLite. PostgreSQL is the optional local database and the intended hosted database.

This note describes the schema on `cursor/stock-dashboard-d7ac`. Alembic head is `c4e8a21b90f3`.

The live Render API account was suspended. Hosted database checks were not completed for this documentation update.

Building numbers, habata contacts, section hours, and stock rules are student **assumptions**. They are not confirmed Bir El Kassaa data.

## Local SQLite path

Default `DATABASE_URL`:

```text
sqlite:///marchelink.db
```

Flask-SQLAlchemy stores that relative file at `backend/instance/marchelink.db`. On startup the API creates `backend/instance/` if needed, then runs `db.create_all()`. A clean local start can still use `db.create_all()`. `flask run` does not require `flask db upgrade`.

The older example value `sqlite:///instance/marchelink.db` is rewritten to `sqlite:///marchelink.db` so it still lands in `backend/instance/`.

`create_all()` creates missing tables. It does not rewrite columns on tables that already exist. Startup helpers add missing columns on an older SQLite file:

- `ensure_assignment_columns()` adds `logistics_requests.assigned_building_id` and `assigned_habata_id`
- `ensure_google_oauth_columns()` adds `users.google_sub`
- `ensure_stock_columns()` adds `buildings.section_id`, `habata_teams.max_concurrent_jobs`, and `logistics_requests.product_id`, `section_id`, and `stock_state`

## PostgreSQL

Set `DATABASE_URL` to a PostgreSQL URL, for example:

```text
postgresql://username:password@host:5432/marchelink
```

`psycopg2-binary` is already in `backend/requirements.txt`. If a host provides `postgres://` or `postgresql://`, the API rewrites the URL to `postgresql+psycopg2://` before connecting, because that is the installed driver.

The same models and `db.create_all()` path are used for local SQLite and local PostgreSQL. On Vercel the API requires the Neon pooled PostgreSQL URL, skips `db.create_all()`, and does not run migrations on cold start. Apply `flask db upgrade` as a separate owner step after a Neon backup. See `docs/deployment.md`.

PostgreSQL is required for stock concurrency claims. `stock_service.py` uses a transaction and, on PostgreSQL, `SELECT … FOR UPDATE` on the request row and the product’s stock rows. SQLite tests cover the business rules. They are not used as proof of row locking.

## Migrations

Flask-Migrate is installed and `migrate.init_app(app, db)` runs. `backend/migrations/` contains:

| Revision | Purpose |
| --- | --- |
| `6970560f62ae` | Initial schema |
| `8f3c1a90b2d4` | `users.google_sub`, `oauth_login_attempts`, `oauth_pending_logins` |
| `c4e8a21b90f3` | Market sections, catalogue, stock tables, and nullable request/building/habata columns |

Upgrade a populated database with `flask db upgrade`. The stock revision adds tables and nullable columns. It does not delete existing users or logistics requests. Downgrade back to `8f3c1a90b2d4` drops the new stock tables and columns.

A local start can still use `db.create_all()`. That is what `flask run` and `python app.py` do today. Use `flask db upgrade` from `backend/` when you want Alembic to create or upgrade the current tables. A local start does not require `flask db upgrade`.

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

Seeded rows are `P-01` to `P-06`.

### `habata_teams`

Fake handling-team catalog. Names and phones are not real contacts.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `name` | Fake team name |
| `phone` | Fake phone |
| `building` | Placeholder building number |
| `building_id` | Optional foreign key to `buildings.id` |
| `available` | Admin on-duty flag. Assignment and completion do not flip this for a single job |
| `is_fake` | True for seeded rows |
| `max_concurrent_jobs` | Optional concurrent-job cap. Null means no invented one-job limit |

Seeded teams are Fake Habata Alpha through Foxtrot. Seeded `max_concurrent_jobs` values are null.

### `oauth_login_attempts`

Short-lived Google authorization requests.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `state` | Unique CSRF value returned by Google |
| `nonce` | OpenID Connect nonce |
| `code_verifier` | PKCE verifier. Stays on the server |
| `created_at`, `expires_at` | Attempt lifetime |
| `consumed_at` | Set when the callback uses the attempt |

### `oauth_pending_logins`

One-time tickets after a verified Google ID token. Used when the person must choose a role, prove an existing password, or finish a linked sign-in. Only the ticket hash is stored.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `ticket_hash` | Unique hash of the one-time ticket |
| `purpose` | `register`, `link`, or `session` |
| `google_sub` | Verified Google subject |
| `email`, `full_name` | Verified Google profile fields |
| `user_id` | Optional foreign key to `users.id` |
| `created_at`, `expires_at` | Ticket lifetime |
| `consumed_at` | Set when the ticket is used |

### `market_sections`

Configurable sections. Seed codes are `fruit-vegetables` and `fish`.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `code` | Unique section code |
| `name` | Display name |
| `description` | Optional text |
| `rules_json` | Admin-edited JSON. Seed data does not invent hours, cold storage, or capacity |
| `is_active` | Inactive sections stay out of the public authenticated list |
| `created_at`, `updated_at` | UTC timestamps |

### `catalog_units`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `code` | Unique unit code. Seeded codes: `kg`, `crate`, `box`, `tonne` |
| `label` | Display label |
| `is_active` | Admin flag |
| `created_at` | UTC timestamp |

### `products`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `code` | Unique product code |
| `name` | Display name, indexed |
| `unit` | Unit string. Not a foreign key to `catalog_units` |
| `section_id` | Required foreign key to `market_sections.id` |
| `is_active` | Inactive products cannot be linked to a new request |
| `created_at`, `updated_at` | UTC timestamps |

### `stock_balances`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `product_id` | Foreign key to `products.id` |
| `building_id` | Optional foreign key to `buildings.id`. Null means unassigned market stock |
| `location_key` | Unique key for product and building, including the unassigned case |
| `physical_qty` | Physical quantity |
| `reserved_qty` | Quantity held for approved catalogue collect requests |
| `updated_at` | UTC timestamp |

Available quantity is physical minus reserved. Stock cannot go negative, and reserved quantity cannot exceed physical quantity.

### `stock_reservations`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `request_id` | Unique foreign key to `logistics_requests.id` |
| `product_id` | Foreign key to `products.id` |
| `quantity` | Held quantity |
| `status` | Hold status. Released or consumed at most once |
| `created_at`, `updated_at` | UTC timestamps |

### `stock_reservation_lines`

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `reservation_id` | Foreign key to `stock_reservations.id` |
| `balance_id` | Foreign key to `stock_balances.id` |
| `quantity` | Quantity reserved from that balance row |

### `stock_movements`

Append-only history.

| Column | Notes |
| --- | --- |
| `id` | Primary key |
| `idempotency_key` | Unique. A retry with the same key is a no-op |
| `product_id` | Foreign key to `products.id` |
| `building_id` | Optional foreign key to `buildings.id` |
| `section_id` | Optional foreign key to `market_sections.id` |
| `request_id` | Optional foreign key to `logistics_requests.id` |
| `actor_user_id` | Optional foreign key to `users.id` |
| `movement_type` | `reserve`, `release`, `inbound`, `outbound`, or `adjust` |
| `quantity` | Movement quantity |
| `physical_before`, `physical_after` | Physical quantity around the movement |
| `reserved_before`, `reserved_after` | Reserved quantity around the movement |
| `notes` | Optional admin or system text |
| `created_at` | UTC timestamp, indexed |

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
- One logistics request may point at one catalogue product and the section copied from that product.
- One logistics request may have one stock reservation.
- One building may be the home building of many habata teams.
- One market section has many products, and may be linked to buildings.
- One product has many stock balances, reservations, and movements.
- One stock reservation has many reservation lines, each pointing at one balance row.
- One user may have pending Google login tickets.
