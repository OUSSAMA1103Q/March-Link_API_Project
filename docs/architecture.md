# MarchéLink architecture

MarchéLink is a student MVP for wholesale-market logistics coordination at Bir El Kassaa. The browser app calls a Flask JSON API. The API stores users, logistics requests, and in-app notifications.

Nothing in this diagram is a live hosted deployment. Local run is the verified path.

## Runtime view

```mermaid
flowchart LR
  Browser["Browser frontend\nHTML / CSS / JS\nport 8080"]
  API["Flask API\nJWT + Swagger\nport 5000"]
  DB[("SQLite locally\nPostgreSQL later")]
  Satellite["EOxCloudless satellite tiles"]
  Weather["Open-Meteo forecast"]
  Holidays["Nager.Date Tunisia holidays"]
  Browser -->|"HTTP JSON\nAuthorization Bearer"| API
  Browser -->|"Leaflet tiles"| Satellite
  API -->|"SQLAlchemy"| DB
  API -->|"HTTPS forecast\nno API key"| Weather
  API -->|"HTTPS holiday list\nno API key"| Holidays
  Google["Google OAuth 2.0\nOpenID Connect"]
  Browser -->|"authorization redirect"| Google
  API -->|"code exchange and ID token check"| Google
```

## Local processes

| Piece | How it runs locally | Default address |
| --- | --- | --- |
| API | `flask run` from `backend/`, or the `api` Docker service | `http://127.0.0.1:5000` |
| Frontend | `python3 serve.py` from `frontend/`, or the `frontend` Docker service | `http://127.0.0.1:8080` |
| Database | SQLite file `backend/instance/marchelink.db` from `DATABASE_URL=sqlite:///marchelink.db` | file on disk |
| Docs | Swagger UI from the API | `http://127.0.0.1:5000/apidocs` |

Docker Compose can start the API and frontend together. PostgreSQL is an optional Compose profile. A later host such as Render would run the same Flask app with Gunicorn. That host step has not been done.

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
  Models["models/\nUser, LogisticsRequest, Notification, Building, Habata,\nMarketSection, Product, Stock"]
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
  Admin --> Inventory
```

## Request flow

1. A buyer or seller registers or logs in with email and password, or with Google, and receives a JWT. Google sign-in is documented in `docs/oauth.md`.
2. The user creates a logistics request. Status starts as `submitted`.
3. An admin approves or rejects, then assigns date, time slot, a placeholder building, and a fake habata team. Older clients may still send location and habata as free text.
4. The owner can cancel only while the request is still `submitted`.
5. After a successful approve, reject, assign, start, complete, or cancel, the API stores an in-app notification for the request owner.

Workflow labels are student MVP assumptions. They are not confirmed Bir El Kassaa market rules.

## Stock and sections

Admins configure market sections, including fruit/vegetables and fish, and a product catalogue. Inventory, movements, and intelligence are admin-only. Buyers and sellers may list catalogue names and units so a request can carry `product_id`. They cannot read stock quantities.

Mandataire is a wholesale-market actor who may stand between producers and buyers. This extension documents that actor and does not add a mandataire login role. Roles stay `buyer`, `seller`, and `admin`.

Stock is not loaded from an external inventory API. Map, weather, and holiday integrations stay as they were.

Section rules live in JSON on each section. This code does not invent Bir El Kassaa hours, fish-market hours, cold-storage rules, or habata capacity.

## Prepared hosting shape

These names are prepared for a later deploy. They are not live.

- API process: Gunicorn, `app:app`, bind `0.0.0.0:$PORT`
- Database: `DATABASE_URL` pointing at PostgreSQL or Neon
- Frontend: static files, calling the API origin configured in the browser
- Secrets: `SECRET_KEY`, `JWT_SECRET_KEY`, and admin bootstrap values stay out of source
