# MarchéLink class diagram

SQLAlchemy models used by the API on `cursor/stock-dashboard-d7ac`. Methods that only serialize, hash passwords, or compute available quantity are included because the frontend, stock views, and admin seed path depend on them.

```mermaid
classDiagram
  class User {
    +Integer id
    +String full_name
    +String email
    +String phone
    +String password_hash
    +String google_sub
    +String role
    +Boolean is_active
    +DateTime created_at
    +set_password(password)
    +check_password(password) bool
    +to_dict()
  }

  class LogisticsRequest {
    +Integer id
    +String request_code
    +Integer user_id
    +String operation_type
    +String product_name
    +Float quantity
    +String unit
    +Date expected_date
    +String preferred_time_slot
    +String vehicle_plate
    +String vehicle_type
    +Date assigned_date
    +String assigned_time_slot
    +String assigned_location
    +String assigned_habata_team
    +Integer assigned_building_id
    +Integer assigned_habata_id
    +Integer product_id
    +Integer section_id
    +String stock_state
    +String status
    +Text admin_notes
    +Text rejection_reason
    +DateTime created_at
    +DateTime updated_at
    +to_dict()
  }

  class Building {
    +Integer id
    +String name
    +String phone
    +String building
    +Boolean available
    +Float latitude
    +Float longitude
    +Boolean is_placeholder
    +Integer section_id
    +to_dict()
  }

  class Habata {
    +Integer id
    +String name
    +String phone
    +String building
    +Integer building_id
    +Boolean available
    +Boolean is_fake
    +Integer max_concurrent_jobs
    +to_dict(workload)
  }

  class MarketSection {
    +Integer id
    +String code
    +String name
    +Text description
    +Text rules_json
    +Boolean is_active
    +DateTime created_at
    +DateTime updated_at
    +rules()
    +to_dict()
  }

  class CatalogUnit {
    +Integer id
    +String code
    +String label
    +Boolean is_active
    +DateTime created_at
    +to_dict()
  }

  class Product {
    +Integer id
    +String code
    +String name
    +String unit
    +Integer section_id
    +Boolean is_active
    +DateTime created_at
    +DateTime updated_at
    +to_dict()
  }

  class StockBalance {
    +Integer id
    +Integer product_id
    +Integer building_id
    +String location_key
    +Float physical_qty
    +Float reserved_qty
    +DateTime updated_at
    +available_qty()
    +to_dict()
  }

  class StockReservation {
    +Integer id
    +Integer request_id
    +Integer product_id
    +Float quantity
    +String status
    +DateTime created_at
    +DateTime updated_at
  }

  class StockReservationLine {
    +Integer id
    +Integer reservation_id
    +Integer balance_id
    +Float quantity
  }

  class StockMovement {
    +Integer id
    +String idempotency_key
    +Integer product_id
    +Integer building_id
    +Integer section_id
    +Integer request_id
    +Integer actor_user_id
    +String movement_type
    +Float quantity
    +Float physical_before
    +Float physical_after
    +Float reserved_before
    +Float reserved_after
    +Text notes
    +DateTime created_at
    +to_dict()
  }

  class Notification {
    +Integer id
    +Integer user_id
    +Integer request_id
    +Text message
    +Boolean is_read
    +DateTime created_at
    +to_dict()
  }

  class OAuthLoginAttempt {
    +Integer id
    +String state
    +String nonce
    +String code_verifier
    +DateTime created_at
    +DateTime expires_at
    +DateTime consumed_at
  }

  class OAuthPendingLogin {
    +Integer id
    +String ticket_hash
    +String purpose
    +String google_sub
    +String email
    +String full_name
    +Integer user_id
    +DateTime created_at
    +DateTime expires_at
    +DateTime consumed_at
  }

  User "1" --> "*" LogisticsRequest : owns
  User "1" --> "*" Notification : receives
  User "0..1" --> "*" OAuthPendingLogin : pending Google ticket
  LogisticsRequest "1" --> "*" Notification : about
  Building "1" --> "*" Habata : home
  LogisticsRequest --> Building : assigned placeholder
  LogisticsRequest --> Habata : assigned fake team
  MarketSection "1" --> "*" Product : catalogue
  MarketSection "0..1" --> "*" Building : optional section
  MarketSection "0..1" --> "*" LogisticsRequest : copied from product
  Product "1" --> "*" StockBalance : stock
  Product "1" --> "*" StockReservation : collect hold
  Product "1" --> "*" StockMovement : history
  LogisticsRequest "0..1" --> "0..1" StockReservation : optional catalogue hold
  StockReservation "1" --> "*" StockReservationLine : splits
  StockBalance "1" --> "*" StockReservationLine : reserved from
  LogisticsRequest --> Product : optional catalogue link
```

`CatalogUnit` is a lookup table of unit codes. Products store the unit as a string. There is no foreign key from `products.unit` to `catalog_units`.

`StockBalance.building_id` may be null. That row is unassigned market stock. `location_key` is unique so one product cannot get two unassigned rows.

OAuth tables store short-lived Google state. They are not a second user account table. Google identity is stored on `users.google_sub` after a verified ID token and the account rules succeed.

## Roles

| Role | Typical actions in this MVP |
| --- | --- |
| `buyer` | Register, create and list own requests, cancel while `submitted`, read catalogue names and units, read own notifications |
| `seller` | Same request, catalogue, and notification actions as `buyer` |
| `admin` | List every request, approve, reject, assign building and habata, start, complete, manage catalogue and stock, read intelligence and the daily board |

Public registration accepts only `buyer` or `seller`. Mandataire is a documented market actor, not a login role. These role meanings are student assumptions.

## Status values on `LogisticsRequest`

`submitted`, `under_review`, `approved`, `scheduled`, `in_progress`, `completed`, `rejected`, `cancelled`.

This MVP does not use `under_review`. Those names are working assumptions.

`stock_state` on a catalogue-linked request may be `reserved`, `received`, `issued`, or `released`. Free-text requests leave `product_id`, `section_id`, and `stock_state` unset.

Habata `available` is an admin on-duty flag. Completing a request does not flip that flag. Building `available` is false while a scheduled or in-progress request holds the building.
