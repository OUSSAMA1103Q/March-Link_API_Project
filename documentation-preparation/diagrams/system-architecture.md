# System architecture draft

Status: draft for later redraw. Matches inspected code and live hosts as of 1 January 2027.

Unverified on the live path: completed Google login; live weather response through the API.

Not present: stock management.

## Local shape on `main`

```mermaid
flowchart LR
  Browser["Browser frontend\nHTML CSS JS\nport 8080"]
  API["Flask API\nJWT and Swagger\nport 5000"]
  DB[("SQLite\nbackend/instance")]
  Tiles["EOxCloudless tiles"]
  Weather["Open-Meteo"]
  Holidays["Nager.Date TN"]
  Google["Google OAuth / OIDC"]

  Browser -->|"JSON + Bearer JWT"| API
  Browser -->|"Leaflet tiles"| Tiles
  Browser -->|"authorization redirect"| Google
  API --> DB
  API --> Weather
  API --> Holidays
  API -->|"code exchange and ID token check"| Google
```

Sources: `backend/app.py`, `docs/architecture.md`, `frontend/js/map.js`, `frontend/js/config.js` on `main`.

## Live shape — deploy branch, not `main`

```mermaid
flowchart LR
  User["Browser"]
  Pages["Cloudflare Pages\nhttps://marchelink.pages.dev"]
  API["Render API\nhttps://marchelink-api-x5ai.onrender.com\nbranch feature/cloud-deployment"]
  Neon[("Neon Postgres\nproject marchelink")]
  Google["Google OAuth / OIDC"]
  Ext["Open-Meteo, Nager.Date, EOxCloudless"]

  User --> Pages
  Pages -->|"HTTPS JSON\nCORS origin Pages"| API
  API --> Neon
  Pages --> Google
  API --> Google
  Pages --> Ext
  API --> Ext
```

Verified: Pages, API health, Swagger, CORS preflight, Google start redirect.  
Unverified: finished Google login.  
Render live API commit at inspection: `0cdeb48`. GitHub deploy-branch head: `7d6b41c`.

## API modules

```mermaid
flowchart TB
  App["app.py"]
  App --> Auth["resources/auth.py"]
  App --> OAuth["resources/oauth.py"]
  App --> Req["resources/requests.py"]
  App --> Admin["resources/admin.py"]
  App --> Notes["resources/notifications.py"]
  App --> Cat["resources/catalog.py"]
  App --> W["resources/weather.py"]
  App --> H["resources/holidays.py"]
```

## Planned, not drawn as current

```mermaid
flowchart LR
  Stock["Stock management\nPLANNED / NOT FOUND\nno GitHub branch on 1 Jan 2027"]
```
