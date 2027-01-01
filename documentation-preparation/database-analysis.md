# Database analysis

Diagram draft: `diagrams/er.md`.

## Engines

Local default on `main`: SQLite. Postgres URLs are rewritten to the psycopg2 driver. [C1] [C23] [C20]

Live hosted database: Neon project `marchelink`, Postgres 16, region `aws-eu-central-1`. Database name used for inspection: `marchelink`. [H3] [H4]

## Schema creation

- Local start still calls `db.create_all()` and then ensures assignment and Google columns. [C1]
- Flask-Migrate revisions: `6970560f62ae` initial schema, `8f3c1a90b2d4` Google OAuth. [C32] [C33]
- Live Neon Alembic head: `8f3c1a90b2d4`. **Implemented and verified.** [H6]
- Deploy start script runs `flask db upgrade` before Gunicorn. [D2]

## Tables verified on Neon

`alembic_version`, `buildings`, `habata_teams`, `logistics_requests`, `notifications`, `oauth_login_attempts`, `oauth_pending_logins`, `users`. [H4]

No stock table was present. [H4]

## Table notes

Column lists below follow the models and `docs/database.md`. They were not all re-described column by column on Neon, except `users`. [C23] [C2]–[C7] [H5]

### users

Unique email. Password hash only. `google_sub` unique when set. Role and `is_active`. [C2] [H5]

### logistics_requests

Unique `request_code`. Foreign key to users. Optional foreign keys to buildings and habata_teams. Status indexed in the model. [C3] [C32]

### buildings

Live catalog: 6 rows, `P-01` to `P-06`, all `is_placeholder` true. **Implemented and verified** as placeholder data, not official market buildings. [H7] [C18]

### habata_teams

Fake handling teams seeded when empty. [C18] Row contents were not copied into this note.

### notifications

Owner and request foreign keys. [C6]

### oauth_login_attempts and oauth_pending_logins

Short-lived Google login state. Ticket stored as a hash. [C7] [C24]

## Integrity rules in application code

The database stores status as a string. Transition rules are enforced in route code, not by a database enum that this preparation inspected. [C3] [C10]

Schedule conflict is an application query over scheduled requests with the same date, slot, and location. [C10]

Catalog hold: a building or habata is treated as held while a request is `scheduled` or `in_progress`. [C19]

## What the database does not store

- Raw passwords. [C2] [D4]
- Google access tokens as the MarchéLink session. [C24] [D4]
- Official Bir El Kassaa building coordinates. Seeded coordinates are labelled placeholders. [C18]

## Gaps

- Later Flask-Migrate revisions will be needed if a future stock schema is added. No such revision exists now. [R4] [H6]
- User counts and personal rows were not exported.
- Whether production uses the pooled Neon URL is stated in deploy docs, not re-read from secret storage. [D3]
