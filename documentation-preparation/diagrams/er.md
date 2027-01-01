# ER draft

Status: draft. Tables match SQLAlchemy models and the live Neon table list.

```mermaid
erDiagram
  USERS ||--o{ LOGISTICS_REQUESTS : owns
  USERS ||--o{ NOTIFICATIONS : receives
  LOGISTICS_REQUESTS ||--o{ NOTIFICATIONS : about
  BUILDINGS ||--o{ HABATA_TEAMS : home
  BUILDINGS ||--o{ LOGISTICS_REQUESTS : assigned_building
  HABATA_TEAMS ||--o{ LOGISTICS_REQUESTS : assigned_habata
  USERS ||--o{ OAUTH_PENDING_LOGINS : optional

  USERS {
    int id PK
    string full_name
    string email UK
    string phone
    string password_hash
    string google_sub UK
    string role
    bool is_active
    datetime created_at
  }

  LOGISTICS_REQUESTS {
    int id PK
    string request_code UK
    int user_id FK
    string operation_type
    string product_name
    float quantity
    string unit
    date expected_date
    string preferred_time_slot
    string vehicle_plate
    string vehicle_type
    date assigned_date
    string assigned_time_slot
    string assigned_location
    string assigned_habata_team
    int assigned_building_id FK
    int assigned_habata_id FK
    string status
    text admin_notes
    text rejection_reason
    datetime created_at
    datetime updated_at
  }

  BUILDINGS {
    int id PK
    string name
    string phone
    string building UK
    bool available
    float latitude
    float longitude
    bool is_placeholder
  }

  HABATA_TEAMS {
    int id PK
    string name
    string phone
    string building
    int building_id FK
    bool available
    bool is_fake
  }

  NOTIFICATIONS {
    int id PK
    int user_id FK
    int request_id FK
    text message
    bool is_read
    datetime created_at
  }

  OAUTH_LOGIN_ATTEMPTS {
    int id PK
    string state UK
    string nonce
    string code_verifier
    datetime created_at
    datetime expires_at
    datetime consumed_at
  }

  OAUTH_PENDING_LOGINS {
    int id PK
    string ticket_hash UK
    string purpose
    string google_sub
    string email
    string full_name
    int user_id FK
    datetime created_at
    datetime expires_at
    datetime consumed_at
  }
```

Live Neon also has `alembic_version`. No stock table.

Live catalog check: six placeholder buildings `P-01` to `P-06`.
