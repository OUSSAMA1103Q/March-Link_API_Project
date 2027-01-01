# Class model notes

This is not the final class diagram. Draft: `diagrams/uml-class.md`.

The repository diagram in `docs/class-diagram.md` matches the SQLAlchemy models for User, LogisticsRequest, Building, Habata, and Notification. It omits the OAuth tables even though those classes exist. The final diagram should include them or explain the omission. [C22] [C7]

## Classes present in code

### User

Table `users`. Fields: id, full_name, email, phone, password_hash, google_sub, role, is_active, created_at. Methods: `set_password`, `check_password`, `to_dict`. Roles stored as strings: buyer, seller, admin. [C2]

`to_dict` does not expose `password_hash` or `google_sub`. [C2]

Live Neon `users` columns match this model, including nullable `google_sub`. [H5]

### LogisticsRequest

Table `logistics_requests`. Owner `user_id`. Operation `bring` or `collect`. Product, quantity, unit, expected date, preferred slot, optional vehicle fields. Admin assignment fields include date, slot, location, habata team text, optional `assigned_building_id` and `assigned_habata_id`. Status string. [C3]

Documented status names: submitted, under_review, approved, scheduled, in_progress, completed, rejected, cancelled. The MVP notes say `under_review` is unused. [C22] [R5]

### Building

Placeholder catalog. Unique `building` number, availability, latitude, longitude, `is_placeholder`. [C4]

### Habata

Table `habata_teams`. Fake name and phone, building label, optional `building_id`, availability, `is_fake`. [C5]

### Notification

`user_id`, `request_id`, message, `is_read`, `created_at`. [C6]

### OAuthLoginAttempt

Server-side state, nonce, PKCE verifier, expiry, consumed time. [C7]

### OAuthPendingLogin

Hashed one-time ticket, purpose `register` / `link` / `session`, Google subject, email, name, optional `user_id`. [C7]

## Relationships supported by foreign keys

- User 1 → many LogisticsRequest. [C2] [C3]
- User 1 → many Notification. [C6]
- LogisticsRequest 1 → many Notification. [C6]
- Building 1 → many Habata through `building_id`. [C4] [C5]
- LogisticsRequest many → optional Building and optional Habata. [C3]
- OAuthPendingLogin many → optional User. [C7]

## Behaviours that are not extra classes

Admin workflow lives in route modules, not in a separate domain class. Assignment helpers are functions in `assignment.py`. Password hashing uses Werkzeug. [C10] [C19] [C2]

## Planned items that must not appear as current classes

No Stock, Product, Payment, or Order class exists on `main` or `feature/cloud-deployment`. [R4] [C2]–[C7]

## Diagram warnings

- Building numbers and habata names are placeholders. [C4] [C5] [C18]
- `docs/class-diagram.md` is a useful draft, not the submission figure.
- The final class diagram was not drawn in this preparation.
