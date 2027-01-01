# Sequence drafts

Status: drafts of implemented flows. Google completion on the live hosts is unverified.

## Email login

```mermaid
sequenceDiagram
  actor User
  participant UI as Frontend
  participant API as Flask API
  participant DB as Database

  User->>UI: Enter email and password
  UI->>API: POST /api/auth/login
  API->>DB: Load user and check password hash
  alt invalid or disabled
    API-->>UI: 401 or 403
  else ok
    API-->>UI: JWT and user profile
    UI->>UI: Store token in localStorage
  end
```

## Create and approve a request

```mermaid
sequenceDiagram
  actor Owner as Buyer or seller
  actor Admin
  participant UI as Frontend
  participant API as Flask API
  participant DB as Database

  Owner->>UI: Submit bring or collect form
  UI->>API: POST /api/requests with JWT
  API->>DB: Insert status submitted
  API-->>UI: Request created

  Admin->>UI: Approve
  UI->>API: POST /api/admin/requests/id/approve
  API->>DB: status approved
  API->>DB: Notification for owner
  API-->>UI: Approved
```

## Google sign-in

```mermaid
sequenceDiagram
  actor User
  participant UI as Frontend
  participant API as Flask API
  participant Google as Google

  User->>UI: Sign in with Google
  UI->>API: GET /api/auth/google/start
  API->>API: Store state, nonce, PKCE verifier
  API-->>UI: 302 to Google authorization
  UI->>Google: Authorization request
  Note over Google: Live consent and callback were not completed in this preparation
  Google-->>API: GET /api/auth/google/callback with code and state
  API->>Google: Exchange code with secret and PKCE verifier
  Google-->>API: ID token
  API->>API: Verify signature, issuer, audience, expiry, nonce, email_verified
  alt new user
    API-->>UI: Ticket, choose buyer or seller
  else existing unlinked email
    API-->>UI: Ticket, prove password to link
  else linked google_sub
    API-->>UI: Ticket, exchange for MarchéLink JWT
  end
```

Verified live: start returns 302 to Google.  
Unverified live: the rest of this sequence.

## Weather for a request

```mermaid
sequenceDiagram
  actor User
  participant UI as Frontend
  participant API as Flask API
  participant OM as Open-Meteo

  User->>UI: Open request
  UI->>API: GET /api/requests/id/weather with JWT
  API->>OM: Forecast for visit date
  alt forecast available
    OM-->>API: Daily data
    API-->>UI: Weather payload
  else failure or out of window
    API-->>UI: Unavailable message
  end
```

A direct Open-Meteo call from the preparation environment returned 429, so the live weather panel was not rechecked.
