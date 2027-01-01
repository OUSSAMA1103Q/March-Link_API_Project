# Presentation outline

Slides are not written here. Presentations start Monday, according to the assignment. Confirm the exact Monday date with Oussama. The deadline given is 15 January 2027.

Suggested length: 10 to 12 slides, plus a live or recorded demo if the course asks. Timing was not specified in the repository.

## Slide 1 — Title

MarchéLink. Logistics coordination for Bir El Kassaa. Web Services, Tunis Business School. Student name to be confirmed.

## Slide 2 — Scope

Bring and collect requests. Admin review and schedule. Not a marketplace. Not payments. Not price publication.

## Slide 3 — Market context

SOTUMAG operates the market of national interest. Official hours and price pages exist. No interview evidence unless Oussama provides it.

## Slide 4 — Users and workflow

Buyer or seller submits. Admin approves or rejects, then assigns date, slot, placeholder building, fake habata. Owner can cancel only while submitted.

Say clearly that these rules are MVP assumptions.

## Slide 5 — Architecture

Frontend, Flask API, database. If the demo uses the live site, name Pages, Render, and Neon. If the demo uses a laptop, say local SQLite.

## Slide 6 — Data model

Show the final class diagram only after it is drawn. Until then, do not present the draft as final.

## Slide 7 — External APIs

Google sign-in, Open-Meteo, Nager.Date, EOxCloudless tiles. Mention licenses and that weather can be unavailable.

## Slide 8 — Security

JWT, roles, hashed passwords, CORS, Google authorization code with PKCE. Do not show secrets.

## Slide 9 — What was verified

Live URLs, Swagger, tests. Separate “implemented” from “completed Google login” and “market validated”.

## Slide 10 — Limits

Placeholders. Safe Browsing on the API host. `main` not merged with deploy. Stock not finished. Market rules unconfirmed.

## Slide 11 — Demo path

Follow `recording-plan.md`. Prefer a path that does not depend on an unproven Google login unless that login has been rechecked.

## Slide 12 — Questions

Invite questions on assumptions, not on invented market results.

## Presentation risks

- Live Render free service may be asleep. Have a local fallback. [S13]
- Google sign-in may hit Safe Browsing. Have email login ready. [L13]
- Do not demo stock screens that do not exist. [R4]
