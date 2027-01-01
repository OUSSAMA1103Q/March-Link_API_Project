# Use case draft

Status: draft of implemented actors and use cases on `main` and the live frontend.

Actors:

- Guest
- Buyer
- Seller
- Admin
- Google, as an external identity provider

Buyer and seller share the same request and notification use cases in this MVP.

```mermaid
flowchart LR
  Guest((Guest))
  Buyer((Buyer))
  Seller((Seller))
  Admin((Admin))
  Google[[Google]]

  Guest --> UC1[Register as buyer or seller]
  Guest --> UC2[Log in with email and password]
  Guest --> UC3[Start Google sign-in]
  UC3 --> Google

  Buyer --> UC4[Create logistics request]
  Buyer --> UC5[List own requests]
  Buyer --> UC6[Cancel own request while submitted]
  Buyer --> UC7[Read own notifications]
  Buyer --> UC8[View map]
  Buyer --> UC9[View weather for own request]

  Seller --> UC4
  Seller --> UC5
  Seller --> UC6
  Seller --> UC7
  Seller --> UC8
  Seller --> UC9

  Admin --> UC10[List all requests]
  Admin --> UC11[Approve or reject]
  Admin --> UC12[Assign date slot building habata]
  Admin --> UC13[Start and complete]
  Admin --> UC14[View holiday warning]
  Admin --> UC15[View buildings and habata catalog]
  Admin --> UC8
```

## Not current use cases

- Buy or sell goods
- Pay
- Publish official prices
- Manage stock — planned only if a later verified branch adds it
- Self-book a slot without admin review — not the current assign flow

## Unverified live use case

Complete Google sign-in through consent, callback, and return to Pages. The start redirect was verified. The rest was not completed in this preparation.
