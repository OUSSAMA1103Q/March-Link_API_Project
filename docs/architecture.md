# MarchéLink architecture

MarchéLink is a student MVP for wholesale-market logistics coordination at Bir El Kassaa. The browser app calls a Flask JSON API. The API stores users, logistics requests, in-app notifications, a configurable catalogue, and admin stock.

This document describes the code on `cursor/stock-dashboard-d7ac`. Local run is the verified path for this branch. The live Render API account was suspended. Live checks against that host were not completed.

Workflow labels, habata meaning, building numbers, stock rules, and market hours are student **assumptions**. They are not confirmed Bir El Kassaa market rules.

## Runtime view

```mermaid
flowchart LR
  Browser["Browser frontend\nHTML / CSS / JS\nLeaflet + Chart.js\nport 8080"]
  API["Flask API\nJWT + Swagger\nport 5000"]
  DB[("SQLite locally\nPostgreSQL optional locally")]
  Satellite["EOxCloudless satellite tiles"]
  Leaflet["Leaflet 1.9.4 from unpkg"]
  Weather["Open-Meteo forecast"]
  Holidays["Nager.Date Tunisia holidays"]
  Browser -->|"HTTP JSON\nAuthorization Bearer"| API
  Browser -->|"map library"| Leaflet
  Browser -->|"Leaflet tiles"| Satellite
  API -->|"SQLAlchemy"| DB
  API -->|"HTTPS forecast\nno API key"| Weather
  API -->|"HTTPS holiday list\nno API key"| Holidays
  Google["Google OAuth 2.0\nOpenID Connect"]
  Browser -->|"authorization redirect"| Google
  API -->|"code exchange and ID token check"| Google
```

Stock is stored in the same database. It is not loaded from an external inventory API.

## Local processes

| Piece | How it runs locally | Default address |
| --- | --- | --- |
| API | `flask run` from `backend/`, or the `api` Docker service | `http://127.0.0.1:5000` |
| Frontend | `python3 serve.py` from `frontend/`, or the `frontend` Docker service | `http://127.0.0.1:8080` |
| Database | SQLite file `backend/instance/marchelink.db` from `DATABASE_URL=sqlite:///marchelink.db` | file on disk |
| PostgreSQL | Optional local install, or `docker-compose.postgres.yml` | `127.0.0.1:5432` when used |
| Docs | Swagger UI from the API | `http://127.0.0.1:5000/apidocs` |

Docker Compose can start the API and frontend together. PostgreSQL is an optional Compose overlay. PostgreSQL is required for the stock row-lock concurrency claims. On this branch the frontend default API origin is `http://127.0.0.1:5000`.

A later host can run the same Flask app with Gunicorn on `0.0.0.0:$PORT`. This branch was not deployed during the documentation update. The live Render API account was suspended, so live health, Swagger, and Google start checks were not completed.

## API modules

```mermaid
flowchart TB
  App["app.py\ncreate_app"]
  Auth["resources/auth.py"]
  OAuth["resources/oauth.py"]
  Requests["resources/requests.py"]
  Admin["resources/admin.py"]
  Notes["resources/notifications.py"]
  Catalog["resources/catalog.py"]
  WeatherApi["resources/weather.py"]
  HolidayApi["resources/holidays.py"]
  Inventory["resources/inventory.py"]
  StockSvc["stock_service.py"]
  Intel["intelligence.py"]
  Models["models/\nUser, LogisticsRequest, Notification,\nBuilding, Habata, OAuthLoginAttempt,\nOAuthPendingLogin, MarketSection,\nCatalogUnit, Product, StockBalance,\nStockReservation, StockReservationLine,\nStockMovement"]
  App --> Auth
  App --> OAuth
  App --> Requests
  App --> Admin
  App --> Notes
  App --> Catalog
  App --> WeatherApi
  App --> HolidayApi
  App --> Inventory
  Auth --> Models
  OAuth --> Models
  Requests --> Models
  Admin --> Models
  Notes --> Models
  Catalog --> Models
  WeatherApi --> Models
  Admin --> HolidayApi
  Inventory --> Models
  Admin --> StockSvc
  Requests --> StockSvc
  Inventory --> StockSvc
  Inventory --> Intel
  StockSvc --> Models
  Intel --> Models
```

## Request flow

1. A buyer or seller registers or logs in with email and password, or with Google, and receives a JWT. Google sign-in is documented in `docs/oauth.md`.
2. The user creates a logistics request. Status starts as `submitted`. The request may include a catalogue `product_id`. Free-text requests keep the older lifecycle and do not move stock.
3. An admin approves or rejects, then assigns date, time slot, a placeholder building, and a fake habata team. Older clients may still send location and habata as free text.
4. Catalogue collect approval reserves available stock. Shortage returns 409 and the request stays `submitted`.
5. The owner can cancel only while the request is still `submitted`.
6. Start moves a scheduled request to `in_progress`. Complete moves it to `completed`, frees a held building, and applies catalogue stock movements.
7. After a successful approve, reject, assign, start, complete, or cancel, the API stores an in-app notification for the request owner.

## Stock, sections, and the admin dashboard

Admins configure market sections, including the seeded labels fruit/vegetables and fish, and a product catalogue. Seeded units are `kg`, `crate`, `box`, and `tonne`. Inventory, movements, intelligence, overview, and the daily board are admin-only. Buyers and sellers may list catalogue names and units so a request can carry `product_id`. They cannot read stock quantities.

Mandataire is a wholesale-market actor who may stand between producers and buyers. This extension documents that actor and does not add a mandataire login role. Roles stay `buyer`, `seller`, and `admin`.

Section rules live in JSON on each section. Seed data stores a configurable placeholder and does not invent Bir El Kassaa hours, fish-market hours, cold-storage rules, or habata capacity.

Habata occupancy is workload-based. Buildings stay exclusive while a scheduled or in-progress request holds them. A habata `available` flag is an admin on-duty switch. A null `max_concurrent_jobs` does not invent a one-job cap.

Admin overview reads `GET /api/admin/overview` and draws Chart.js charts. When the five charted status counts sum to zero, the frontend shows `No requests yet.` The daily board reads `GET /api/admin/board`. Overview `today` on the API uses UTC. The frontend daily board and overview board list use the Africa/Tunis date.

Map tiles come from EOxCloudless. Leaflet is loaded from the unpkg CDN. Chart.js is served from the frontend origin so the Content-Security-Policy `script-src` list does not need a Chart.js host.

## Prepared hosting shape

These names are prepared for a later deploy. They do not mean this branch is live.

- API process: Gunicorn, `app:app`, bind `0.0.0.0:$PORT`
- Database: `DATABASE_URL` pointing at PostgreSQL or Neon
- Frontend: static files, calling the API origin configured in the browser
- Secrets: `SECRET_KEY`, `JWT_SECRET_KEY`, Google client values, and admin bootstrap values stay out of source

The live Render API account was suspended. Live checks were not completed.
