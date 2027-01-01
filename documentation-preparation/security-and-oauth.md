# Security and OAuth

No secrets, tokens, client secrets, or live OAuth query strings are recorded here.

## Email and password — implemented and verified in tests

- Register requires password length, email format, and field lengths. Invalid input returns 400. [R5] [T1]
- Public roles: buyer or seller. Admin register is rejected. [C8]
- Duplicate register returns `Unable to complete registration`. [C8] [R5]
- Passwords are hashed with Werkzeug. [C2]
- Login issues a JWT. Access tokens expire after 8 hours. [C13]
- Disabled accounts cannot use authenticated routes. [C14]
- Login and register: 20 attempts per IP per 15 minutes, in memory. [C15]
- The API refuses to start if `SECRET_KEY` or `JWT_SECRET_KEY` is missing, blank, or a known development default. [C13]
- `.env.example` leaves secret fields blank. [C34]

Live unauthenticated calls to protected endpoints returned 401. **Implemented and verified** for missing-token rejection. [L11]

## Authorization

- Admin decorator requires an active admin. Other roles receive 403. [C14]
- A user reading another user’s request or notification receives 404 in the documented MVP rule. Tests cover cross-user hiding. [R5] [T1]
- Frontend admin hash routes redirect non-admins. [C26]

## Google OAuth and OpenID Connect — implemented; live completion not fully tested

Documented and coded flow: [C24] [C9] [C12]

1. Browser opens `/api/auth/google/start`.
2. API redirects to Google with `response_type=code`, `openid email profile`, `state`, `nonce`, and PKCE `S256`.
3. Callback checks `state`, exchanges the code on the server with the client secret and PKCE verifier.
4. ID token checks: signature via Google JWKS, issuer, audience, expiry, issued-at, subject, nonce, verified email.
5. MarchéLink JWT is issued only after account rules succeed.
6. New Google users choose buyer or seller. Google cannot create an admin.
7. A matching email does not take over an existing password account. Linking requires that account’s password.

This matches RFC 6749 authorization code, RFC 7636 PKCE, and OpenID Connect ID-token checks at the design level. [S1] [S2] [S4] [S6]

OAuth tests on `main`: included in the 53 passing tests. They use a test client id, not a live Google account. [T1] `/agent/repos/March-Link_API_Project/tests/test_oauth.py`

Live start on 1 January 2027: HTTP 302 to `accounts.google.com`, authorization-code and S256 parameters present. **Implemented and verified** for the start redirect only. [L9]

Not verified in this preparation: Google consent, callback, token exchange, role choice, account link, and return to the Pages frontend.

`feature/cloud-deployment` `PROJECT_STATUS.md` still says production Google sign-in is unfinished until credentials and redirect URI are set. Live start now redirects to Google, so that status sentence is stale relative to the current start route. Completion remains unproven. [R7] [L9]

## Browser session storage

The frontend stores the MarchéLink JWT and user profile in `localStorage`. Logout clears them. [C28] The live privacy page describes that browser storage. [L2] [D4]

This is convenient for a static frontend. It is weaker than an HttpOnly cookie if a script injection occurs. The manuscript can state the fact without claiming a penetration test.

## CORS and hosted frontend

`main` allows local origins plus `CORS_ORIGINS`. Wildcard is ignored. [C13]

Live preflight from `https://marchelink.pages.dev` returned that origin. **Implemented and verified.** [L10]

## Safe Browsing

On 1 January 2027 the Google Transparency Report page for the Render API host said some pages are unsafe and used social-engineering wording. The Pages host said no unsafe content found. [L13] [L14]

This can affect Google sign-in in browsers that enforce Safe Browsing. It is an open deployment issue. Cause and review status were not established here.

## Privacy and terms

Live public pages exist and describe the student MVP, hashed passwords, optional Google sign-in, and no payments. [L2] [L3] [D4] [D5]

They are not a legal opinion. The privacy page says so. [D4]

## Secrets handling

This preparation did not read Render or Neon secret values. Repository examples keep secrets blank. [C34] [D3]

## Stock

No stock authorization rules exist on the inspected branches. [R4]
