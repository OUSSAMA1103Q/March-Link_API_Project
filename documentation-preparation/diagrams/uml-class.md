# UML class draft

Status: draft, not the final class diagram. Built from SQLAlchemy models on `main`.

`docs/class-diagram.md` omits the OAuth classes. This draft includes them because the models exist.

Placeholder and fake data are noted on Building and Habata.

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
  LogisticsRequest "1" --> "*" Notification : about
  Building "1" --> "*" Habata : home
  LogisticsRequest --> Building : optional assigned placeholder
  LogisticsRequest --> Habata : optional assigned fake team
  OAuthPendingLogin --> User : optional link target
```

No Stock class. Status `under_review` is a stored name that the MVP notes say is unused.
