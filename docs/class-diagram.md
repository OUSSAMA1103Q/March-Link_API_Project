# MarchéLink class diagram

SQLAlchemy models used by the API. Methods that only serialize or hash passwords are included because the frontend and admin seed path depend on them.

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
    +to_dict()
  }

  class MarketSection {
    +Integer id
    +String code
    +String name
    +Text rules_json
    +Boolean is_active
  }

  class Product {
    +Integer id
    +String code
    +String name
    +String unit
    +Integer section_id
  }

  class StockBalance {
    +Integer product_id
    +Integer building_id
    +Float physical_qty
    +Float reserved_qty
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

  User "1" --> "*" LogisticsRequest : owns
  User "1" --> "*" Notification : receives
  LogisticsRequest "1" --> "*" Notification : about
  Building "1" --> "*" Habata : home
  LogisticsRequest --> Building : assigned placeholder
  LogisticsRequest --> Habata : assigned fake team
  MarketSection "1" --> "*" Product : catalogue
  Product "1" --> "*" StockBalance : stock
  LogisticsRequest --> Product : optional catalogue link
```

## Roles

| Role | Typical actions in this MVP |
| --- | --- |
| `buyer` | Register, create and list own requests, cancel while `submitted`, read own notifications |
| `seller` | Same request and notification actions as `buyer` |
| `admin` | List every request, approve, reject, assign building and habata, start, complete, manage catalogue and stock |

Public registration accepts only `buyer` or `seller`.

## Status values on `LogisticsRequest`

`submitted`, `under_review`, `approved`, `scheduled`, `in_progress`, `completed`, `rejected`, `cancelled`.

This MVP does not use `under_review`. Those names are working assumptions.
