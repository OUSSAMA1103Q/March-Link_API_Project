# External integrations

The course brief asks to prefer existing external APIs where useful. [X1]

## Google OAuth 2.0 / OpenID Connect

- Purpose: optional sign-in. [C24]
- Endpoints in code: Google authorization, token, JWKS. [C12]
- Status: implemented on `main`; unit-tested with fakes [T1]; live start redirect verified [L9]; live completed login **not fully tested**.
- Official docs: [S4] [S6]

## Open-Meteo

- Purpose: forecast for the visit date at approximate Bir El Kassaa coordinates `36.7266`, `10.2259`, timezone `Africa/Tunis`. [C16]
- No API key in the module. [C16]
- Official docs: [S8]
- Tests mock the forecast path and passed on `main`. [T1]
- Live Open-Meteo call from this environment on 1 January 2027 returned HTTP 429, daily limit exceeded. [L16]
- Status: **implemented**; live forecast through the deployed API **not re-verified in this session**. Earlier project checks are historical only. [X2]

If Open-Meteo fails, the API is documented to return an unavailable message and leave the rest of the workflow running. [R5]

## Nager.Date

- Purpose: warn when an admin chooses a Tunisian public holiday. Scheduling is not blocked. The warning does not claim the market is closed. [C17] [R5]
- Code URL pattern: `https://nagerholidays.com/api/v4/Holidays/TN/{year}`. [C17]
- Official v4 docs: [S9]
- Live call in this preparation: HTTP 200, Tunisia 2027 list includes New Year's Day. [L15]
- Status: **implemented and verified** for the public holiday API response. The admin holiday endpoint itself requires a JWT; unauthenticated live call was not used as a success check. [L11]

## EOxCloudless satellite tiles

- Purpose: map background. No API key. [C29]
- Attribution string is in `frontend/js/map.js`. [C29]
- License page: 2025 layer requires attribution; non-commercial university use is allowed under CC BY-NC-SA 4.0. [S12]
- Live tile request returned HTTP 200. [L17]
- Status: **implemented and verified** for tile download. Official building positions are not claimed. [C18]

## Leaflet

- Loaded from unpkg 1.9.4 with integrity attributes. [C30]
- Official site: [S10]
- Status: **implemented**. Map rendering on the live site was not re-opened in a browser during this preparation. Prior screenshots exist in the project store and were not treated as a new verification. [X2]

## unpkg

Leaflet CSS and JS are loaded from `https://unpkg.com`. Hosted Content-Security-Policy on the deploy branch allows that origin. [C30] [D6]

## Integrations not present

- No payment provider.
- No SMS or email sender.
- No official SOTUMAG or ONAGRI price API is called. [C1] [X1]
- No stock API. [R4]

## Professor requirement

The current MVP does integrate external services: Google, Open-Meteo, Nager.Date, and map tiles. That statement is about the code and the live checks above, not about market adoption.
