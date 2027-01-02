# MarchéLink frontend

This folder is the browser app for MarchéLink. It calls the real Flask API. It does not use hardcoded demonstration records.

## Open it locally

1. Start the API from `backend/` on port 5000 (see the project README).
2. From this `frontend/` folder:

```bash
python3 serve.py
```

3. Open [http://127.0.0.1:8080](http://127.0.0.1:8080).

If the API is on another local address, open:

```
http://127.0.0.1:8080/?api=http://127.0.0.1:5000
```

The `?api=` override accepts only `http://127.0.0.1` or `http://localhost` URLs. An expired login token is treated as signed out.

## Hosted API address

Local pages keep calling `http://127.0.0.1:5000`. A Cloudflare Pages publish must set `HOSTED_API_BASE` in `js/config.js` to the Vercel API origin, and must add that origin to `connect-src` in `_headers`. Leave `HOSTED_API_BASE` blank until the Vercel hostname is copied from the Vercel project. This folder is not published from the Vercel API preparation.

## Docker local run

From the project root:

```bash
docker compose up --build
```

That starts the API on port 5000 and this frontend on port 8080. Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Docker here is a local run only. It does not deploy the app.

You can also run only the API in Docker and keep this `serve.py` process on the host.

## Who can do what

- Buyers and sellers register, log in with email and password or Google, send requests, cancel a request that is still waiting for review, read notifications, open the map, and see their assigned building, habata team, and weather. New Google users choose buyer or seller. An existing password account is linked only after that password is entered.
- Admins review requests, see building and habata availability, assign a schedule from the map or the form, use the daily board, and start or complete a visit. If the chosen date is a Tunisian public holiday, the form warns and names the holiday. Scheduling is still allowed.
- Admins also open Stock, Intelligence, and Catalogue. Overview and the daily board read live API figures and charts. Chart.js is served from `js/vendor/chart.umd.min.js`, so the existing Content-Security-Policy does not need a new script host.

Building numbers and map markers are placeholders. Habata names and phones are fake. The map opens closer on the wholesale market and uses EOxCloudless satellite tiles, which need no API key. The forecast comes from Open-Meteo through the API.

Public registration cannot create an admin. Seed a local admin from `backend/.env` as described in the project README.

Workflow labels in the interface are student MVP assumptions. They are not confirmed Bir El Kassaa market rules.
