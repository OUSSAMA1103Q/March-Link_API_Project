# Google sign-in: OAuth 2.0 and OpenID Connect

MarchéLink uses Google as the existing OAuth 2.0 authorization server. The app is a confidential client. The browser never receives the Google client secret, and the implicit flow is not implemented.

Google is used with OpenID Connect on top of the authorization-code grant. After Google returns, the API still issues the existing MarchéLink JWT. Email and password login, and the buyer, seller, and admin roles, stay in place.

## Local and Docker addresses

| Setting | Value |
| --- | --- |
| OAuth client type in Google Cloud Console | Web application |
| Redirect URI, local and Docker | `http://127.0.0.1:5000/api/auth/google/callback` |
| Start URL | `http://127.0.0.1:5000/api/auth/google/start` |
| Frontend after Google returns | `http://127.0.0.1:8080` |
| Client ID and secret | `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `backend/.env` only |

Docker Compose maps the API to port 5000, so the redirect URI is the same as a host `flask run`. The values are passed at runtime from `backend/.env`. They are not copied into the image.

## Hosted Vercel redirect

The previous live API callback was `https://marchelink-api-x5ai.onrender.com/api/auth/google/callback`. The frontend origin stays `https://marchelink.pages.dev`.

The Vercel callback must use the Vercel API host:

```text
https://<vercel-production-host>/api/auth/google/callback
```

Copy `<vercel-production-host>` from the Vercel project after it exists. Do not guess that hostname. Then add the exact URI to the Google Web client, set `GOOGLE_REDIRECT_URI` on Vercel to the same value, and set `FRONTEND_URL` to `https://marchelink.pages.dev`. The step list is in `docs/deployment.md`.

## Account-linking rule

Google login identifies a returning Google user by the verified ID-token `sub`, stored as `users.google_sub`.

If no MarchéLink user has that `sub`:

1. If no user has the Google email, the person must choose `buyer` or `seller`. The API then creates the account. `admin` is refused. Google never creates an admin.
2. If a user already has that email, Google login does **not** sign that account in and does **not** attach the Google `sub`. A matching email is not proof of ownership.
3. Linking happens only when the person proves ownership of the existing account by submitting that account's email and password. The password check is the same check used by `POST /api/auth/login`. A wrong password leaves the account unchanged.
4. An account that is already linked to a different Google `sub` is not relinked.
5. An admin can use Google only after that admin account is linked by proving the admin password. Google sign-in still cannot create an admin.

A Google email that is missing or not verified is rejected before any of these steps.

## RFC 6749 mapping

### Authorization request — RFC 6749 section 4.1.1

`GET /api/auth/google/start` redirects to Google's authorization endpoint with:

| Parameter | Value | Why |
| --- | --- | --- |
| `response_type` | `code` | Authorization-code grant. `token` is not requested. |
| `client_id` | `GOOGLE_CLIENT_ID` | Public client identifier |
| `redirect_uri` | configured callback | Must match the Google client exactly |
| `scope` | `openid email profile` | OpenID Connect plus email and profile |
| `state` | random server value | CSRF protection. RFC 6749 section 10.12 recommends state. |
| `nonce` | random server value | OpenID Connect replay protection |
| `code_challenge` | S256 of the verifier | PKCE, RFC 7636, used with this code flow |
| `code_challenge_method` | `S256` | `plain` is not used |

The state, nonce, and PKCE verifier are stored in `oauth_login_attempts`. The client secret is not sent to the browser.

### User authorization — RFC 6749 section 4.1.2

Google authenticates the person and redirects to the registered redirect URI with `code` and `state`, or with `error`.

### Access token request — RFC 6749 section 4.1.3

`GET /api/auth/google/callback` checks `state` against the stored attempt, then the server calls Google's token endpoint with:

| Parameter | Value |
| --- | --- |
| `grant_type` | `authorization_code` |
| `code` | code from the callback |
| `redirect_uri` | the same redirect URI |
| `client_id` and `client_secret` | from the environment |
| `code_verifier` | the stored PKCE verifier |

A missing or unknown `state` is rejected. A missing PKCE verifier is rejected. The code is exchanged only on the backend. Authlib builds the authorization URL and performs the token request.

### Access token response — RFC 6749 section 4.1.4

The API reads `id_token` from the token response. The Google access token is not stored and is not used as the MarchéLink session. The MarchéLink JWT is issued only after the account rules succeed.

### What this app does not use

- Implicit grant, RFC 6749 section 4.2. There is no `response_type=token` path.
- Resource-owner password grant, RFC 6749 section 4.3, for Google. Local email and password login is a separate MarchéLink login, not a Google grant.
- Client credentials, RFC 6749 section 4.4.

## OpenID Connect checks

The backend verifies the ID token before it trusts `sub` or `email`:

| Check | Rule |
| --- | --- |
| Signature | Verified with Google's JWKS from `https://www.googleapis.com/oauth2/v3/certs` |
| Issuer | `https://accounts.google.com` or `accounts.google.com` |
| Audience | Must equal `GOOGLE_CLIENT_ID` |
| Expiry | `exp` must be present and still valid |
| Issued at | `iat` must be present |
| Subject | `sub` must be present |
| Nonce | Must match the nonce stored for this authorization request |
| Email | Must be present and `email_verified` must be true |

A token that fails any of these checks does not create a session, a pending registration, or a link.

## After a valid ID token

1. If `users.google_sub` matches, the API redirects to the frontend with a one-time ticket. The frontend exchanges that ticket for the existing JWT.
2. If the email belongs to an existing account that is not linked to this `sub`, the frontend asks for that account's email and password.
3. If the email is unused, the frontend asks for `buyer` or `seller`.

The JWT is the same access token used by email and password login. It still expires after 8 hours.

## Environment

`backend/.env.example` lists the names with blank secret values:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `FRONTEND_URL`

Do not commit `backend/.env` or real client secrets.
