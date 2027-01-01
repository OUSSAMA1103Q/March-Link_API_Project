# Sources and references

Inspection window: 1 January 2027, about 22:53–23:30 Africa/Tunis.

Status labels used in this folder:

- **Implemented and verified** — present in code and checked in this preparation, or checked live with recorded evidence.
- **Implemented but not fully tested** — present in code, with incomplete live or end-to-end proof.
- **Planned** — named as future work, not present as finished code.
- **Needs more implementation** — a gap remains before the academic or market claim can be made.
- **Needs real-market validation** — a student assumption that the market has not confirmed.

Do not treat a URL as deployed evidence unless this preparation, or a cited live check, actually reached it.

## How to cite

Each research file uses short source IDs. The manuscript should turn those IDs into a reference list. Official market, legal, and product pages are preferred over secondary summaries.

## Repository and branches

| ID | Source | What it supports |
| --- | --- | --- |
| R1 | https://github.com/OUSSAMA1103Q/March-Link_API_Project | Public repository |
| R2 | `main` at `ecd9090d765230d4f262f4b24dec0cbe88548523` — *Add Google sign-in with authorization code, PKCE, and ID token checks* | Latest `main` used as the documentation branch base |
| R3 | `feature/cloud-deployment` at `7d6b41ca1a545cac5fd135e125615d47d7e2e92a` — *Point legal links at the Pages URLs that return 200* | Live-deployment branch head on GitHub |
| R4 | GitHub branch list for `OUSSAMA1103Q/March-Link_API_Project`, fetched 1 Jan 2027 | No `stock-management` branch was listed |
| R5 | `/agent/repos/March-Link_API_Project/README.md` on `main` | Local run, MVP rules, and the stale statement that nothing is deployed |
| R6 | `/agent/repos/March-Link_API_Project/PROJECT_STATUS.md` on `main` | `main` still records no Render, Neon, or Pages deploy |
| R7 | `git show origin/feature/cloud-deployment:PROJECT_STATUS.md` | Hosted URLs recorded on the deploy branch; production Google sign-in still listed as unfinished in that file |
| R8 | `git diff --stat origin/main origin/feature/cloud-deployment` | Deploy branch adds hosted config, `start.sh`, privacy/terms, verification file |
| R9 | https://github.com/OUSSAMA1103Q/March-Link_API_Project/pull/4 | Open deploy PR; not merged |
| R10 | https://github.com/OUSSAMA1103Q/March-Link_API_Project/pull/3 | Google OAuth PR, merged into `main` |

## Code on `main`

| ID | Path |
| --- | --- |
| C1 | `/agent/repos/March-Link_API_Project/backend/app.py` |
| C2 | `/agent/repos/March-Link_API_Project/backend/models/user.py` |
| C3 | `/agent/repos/March-Link_API_Project/backend/models/logistics_request.py` |
| C4 | `/agent/repos/March-Link_API_Project/backend/models/building.py` |
| C5 | `/agent/repos/March-Link_API_Project/backend/models/habata.py` |
| C6 | `/agent/repos/March-Link_API_Project/backend/models/notification.py` |
| C7 | `/agent/repos/March-Link_API_Project/backend/models/oauth_login.py` |
| C8 | `/agent/repos/March-Link_API_Project/backend/resources/auth.py` |
| C9 | `/agent/repos/March-Link_API_Project/backend/resources/oauth.py` |
| C10 | `/agent/repos/March-Link_API_Project/backend/resources/admin.py` |
| C11 | `/agent/repos/March-Link_API_Project/backend/resources/requests.py` |
| C12 | `/agent/repos/March-Link_API_Project/backend/oauth_google.py` |
| C13 | `/agent/repos/March-Link_API_Project/backend/security_config.py` |
| C14 | `/agent/repos/March-Link_API_Project/backend/auth_utils.py` |
| C15 | `/agent/repos/March-Link_API_Project/backend/rate_limit.py` |
| C16 | `/agent/repos/March-Link_API_Project/backend/weather.py` |
| C17 | `/agent/repos/March-Link_API_Project/backend/holidays.py` |
| C18 | `/agent/repos/March-Link_API_Project/backend/seed_resources.py` |
| C19 | `/agent/repos/March-Link_API_Project/backend/assignment.py` |
| C20 | `/agent/repos/March-Link_API_Project/backend/requirements.txt` |
| C21 | `/agent/repos/March-Link_API_Project/docs/architecture.md` |
| C22 | `/agent/repos/March-Link_API_Project/docs/class-diagram.md` |
| C23 | `/agent/repos/March-Link_API_Project/docs/database.md` |
| C24 | `/agent/repos/March-Link_API_Project/docs/oauth.md` |
| C25 | `/agent/repos/March-Link_API_Project/docs/deployment.md` on `main` (still says nothing deployed) |
| C26 | `/agent/repos/March-Link_API_Project/frontend/js/app.js` |
| C27 | `/agent/repos/March-Link_API_Project/frontend/js/config.js` on `main` (local API only) |
| C28 | `/agent/repos/March-Link_API_Project/frontend/js/api.js` |
| C29 | `/agent/repos/March-Link_API_Project/frontend/js/map.js` |
| C30 | `/agent/repos/March-Link_API_Project/frontend/index.html` |
| C31 | `/agent/repos/March-Link_API_Project/render.yaml` on `main` |
| C32 | `/agent/repos/March-Link_API_Project/backend/migrations/versions/6970560f62ae_initial_schema.py` |
| C33 | `/agent/repos/March-Link_API_Project/backend/migrations/versions/8f3c1a90b2d4_google_oauth.py` |
| C34 | `/agent/repos/March-Link_API_Project/backend/.env.example` |

## Code on `feature/cloud-deployment`

| ID | Path or fact |
| --- | --- |
| D1 | `git show origin/feature/cloud-deployment:frontend/js/config.js` — hosted pages call the Render API |
| D2 | `git show origin/feature/cloud-deployment:backend/start.sh` |
| D3 | `git show origin/feature/cloud-deployment:docs/deployment.md` |
| D4 | `git show origin/feature/cloud-deployment:frontend/privacy.html` |
| D5 | `git show origin/feature/cloud-deployment:frontend/terms.html` |
| D6 | `git show origin/feature/cloud-deployment:frontend/_headers` |
| D7 | `git diff origin/main origin/feature/cloud-deployment -- backend/app.py` — `pool_pre_ping` and verification route |

## Tests run in this preparation

| ID | Command and result |
| --- | --- |
| T1 | `python3 -m pytest tests` on `main` / this branch base: **53 passed** |
| T2 | `python3 -m pytest tests` on detached `feature/cloud-deployment` at `7d6b41c`: **54 passed** |

## Live HTTP checks, 1 January 2027

Checks used a browser User-Agent. Secret values, tokens, and OAuth query strings are omitted.

| ID | Check | Result |
| --- | --- | --- |
| L1 | `GET https://marchelink.pages.dev` | HTTP 200, MarchéLink HTML |
| L2 | `GET https://marchelink.pages.dev/privacy` | HTTP 200, privacy policy text |
| L3 | `GET https://marchelink.pages.dev/terms` | HTTP 200, terms text |
| L4 | `GET https://marchelink-api-x5ai.onrender.com/` | HTTP 200 JSON, `MarchéLink API is running`, version `0.4.0` |
| L5 | `GET https://marchelink-api-x5ai.onrender.com/apidocs` | HTTP 200 after redirect to `/apidocs/`, Flasgger UI |
| L6 | `GET https://marchelink-api-x5ai.onrender.com/apispec_1.json` | HTTP 200, 27 paths, version `0.4.0` |
| L7 | Hosted `https://marchelink.pages.dev/js/config.js` | Production API origin is the Render URL |
| L8 | Hosted `https://marchelink.pages.dev/js/app.js` | Login page includes Sign in with Google |
| L9 | `GET /api/auth/google/start` | HTTP 302 to `accounts.google.com` authorization endpoint, `response_type=code`, `code_challenge_method=S256` |
| L10 | CORS preflight `OPTIONS /api/auth/login` with `Origin: https://marchelink.pages.dev` | `Access-Control-Allow-Origin: https://marchelink.pages.dev` |
| L11 | Unauthenticated `GET /api/buildings`, `/api/weather`, `/api/admin/requests`, `/api/habata`, `/api/notifications`, `/api/auth/me` | HTTP 401, missing Authorization header |
| L12 | `GET https://marchelink-api-x5ai.onrender.com/google2ee7536e1921e8ec.html` | HTTP 200 |
| L13 | Google Safe Browsing page for the Render host | “Some pages on this site are unsafe”; social-engineering wording; last updated 1 Jan 2027. https://transparencyreport.google.com/safe-browsing/search?url=https://marchelink-api-x5ai.onrender.com |
| L14 | Google Safe Browsing page for `https://marchelink.pages.dev` | “No unsafe content found”; last updated 1 Jan 2027. https://transparencyreport.google.com/safe-browsing/search?url=https://marchelink.pages.dev |
| L15 | `GET https://nagerholidays.com/api/v4/Holidays/TN/2027` | HTTP 200 JSON including 2027-01-01 New Year's Day |
| L16 | `GET https://api.open-meteo.com/v1/forecast?...` from this environment | HTTP 429, daily request limit exceeded. Live weather was **not** re-verified in this session |
| L17 | EOxCloudless tile request | HTTP 200, `image/jpeg` |

Completed Google account login, callback, and token exchange were **not** performed in this preparation.

## Hosting consoles, read-only

| ID | Source | Fact used |
| --- | --- | --- |
| H1 | Render `get_service` for `marchelink-api` | Free web service, Frankfurt, branch `feature/cloud-deployment`, URL `https://marchelink-api-x5ai.onrender.com`, not suspended |
| H2 | Render `list_deploys` | Live deploy `dep-dcs1gp8473hc73fn9uag`, commit `0cdeb48558b009cc78bca3f81f7c9092f94353c4`, finished 1 Jan 2027 22:20 Africa/Tunis |
| H3 | Neon `list_projects` | Project `marchelink` (`dawn-grass-64266949`), `aws-eu-central-1`, Postgres 16 |
| H4 | Neon `get_database_tables` on database `marchelink` | Tables: `alembic_version`, `buildings`, `habata_teams`, `logistics_requests`, `notifications`, `oauth_login_attempts`, `oauth_pending_logins`, `users` |
| H5 | Neon `describe_table_schema` for `users` | Includes `google_sub`; unique indexes on email and `google_sub` |
| H6 | Neon SQL `SELECT version_num FROM alembic_version` | Head `8f3c1a90b2d4` |
| H7 | Neon SQL building catalog | 6 rows, `P-01` to `P-06`, `is_placeholder` true |

No connection strings, passwords, or user rows were copied into this folder.

## Official market, legal, and statistical sources

| ID | Source | Claim it can support |
| --- | --- | --- |
| M1 | http://www.sotumag.com.tn/ fetched 1 Jan 2027 | SOTUMAG site for Marché Bir Kassaâ; address Route de Naassen, Bir Kassaâ, 2059 Ben Arous; phone (+216) 71 384 200; opening hours Monday–Friday 7:45–14:40, Saturday 7:45–13:10; daily weighted average prices published on the home page |
| M2 | https://www.onagri.nat.tn/Marche-de-gros-bir-el-kasaa/fr/62 and English page `/us/62` | ONAGRI publishes daily and monthly price monitoring (*mercuriale*) for the MIN of Bir El Kassaa |
| M3 | https://tunis-stockexchange.com/en/sotumag-information | SOTUMAG created 4 December 1980; listed; social object is management, organisation and operation of wholesale markets in Tunisia; address Naâssen Road, Bir Kassâa, Ben Arous |
| M4 | https://www.cmf.tn/sites/default/files/pdfs/emetteurs/informations/rapports-societes/rapport_annuel_2025_sotumag.pdf | SOTUMAG 2025 activity report, published via CMF. Identity card, facilities, participants, 2025 quantities and turnover, information-system risk note, planned market upgrade study |
| M5 | https://jort.tn/view/journal-officiel/fr/1998/067/decret-98-1629/ | Decree 98-1629 of 10 August 1998 approving the wholesale-market master plan; wholesale markets of national interest; storage and conservation spaces required |
| M6 | https://www.fao.org/investment-centre/latest/news/detail/Upgrading-Wholesale-Food-Markets-For-Food-System-Resilience/en | FAO Investment Centre note, 25 August 2022: wholesale food markets connect professional buyers and sellers; infrastructure, logistics, and governance matter |
| M7 | https://www.fao.org/4/AB790E/ab790e05.htm | FAO chapter on wholesale-market functions: physical exchange, sorting, price formation, information exchange |
| M8 | https://commerce.gov.tn/societe_tunisienne_de_marches_de_gros | Search snippet only. Direct fetch from this environment failed (connection dropped). Do not cite unread page text |

Wikipedia and unsourced “largest market” claims from secondary sites are not used as evidence.

Quantity figures from M4 use the report’s own spacing. In the extracted text they appear as `409 491` tonnes in 2025 and `402 176` tonnes in 2024. The manuscript should quote the PDF, not a rewritten statistic.

## Existing products, official pages only

These are commercial dock and yard appointment products. They are comparators, not Bir El Kassaa systems. Vendor marketing percentages are vendor claims.

| ID | Source |
| --- | --- |
| P1 | https://www.goramp.com/industries/wholesale-logistics |
| P2 | https://transportation.trimble.com/en/solutions/dock-and-yard/time-slot-management |
| P3 | https://www.myleodsc.com/en/slot-management |
| P4 | https://getconduit.ai/dock-scheduling |
| P5 | https://terminal-industries.com/modules/carrier-appointments |

No official public page was found, in this preparation, for a SOTUMAG appointment or logistics-request portal. M4 says commercial transactions inside the market already use purpose-built software for invoicing, quantities, weight, and prices. That is an internal market system, not a public MarchéLink equivalent.

## Technical standards and vendor docs

| ID | Source |
| --- | --- |
| S1 | https://www.rfc-editor.org/info/rfc6749/ — OAuth 2.0 |
| S2 | https://www.rfc-editor.org/info/rfc7636/ — PKCE |
| S3 | https://www.rfc-editor.org/info/rfc9700/ — OAuth 2.0 security best current practice |
| S4 | https://openid.net/specs/openid-connect-core-1_0.html — OpenID Connect Core 1.0 |
| S5 | https://datatracker.ietf.org/doc/html/rfc7519 — JWT |
| S6 | https://developers.google.com/identity/protocols/oauth2/web-server — Google OAuth web-server flow |
| S7 | https://flask.palletsprojects.com/ — Flask |
| S8 | https://open-meteo.com/en/docs — Open-Meteo forecast API |
| S9 | https://raw.githubusercontent.com/nager/Nager.Date/main/doc/examples/rest-api.md — Nager.Date v4 |
| S10 | https://leafletjs.com/ — Leaflet |
| S11 | https://cloudless.eox.at/ — EOxCloudless |
| S12 | https://cloudless.eox.at/documentation/license and https://cloudless.eox.at/license-non-commercial — attribution and CC BY-NC-SA 4.0 for 2018–2025 layers |
| S13 | https://render.com/docs/free — free web services spin down after 15 minutes idle; ephemeral filesystem |
| S14 | https://neon.tech/docs/introduction — Neon managed Postgres |
| S15 | https://pages.cloudflare.com/ — Cloudflare Pages static hosting |

## Project-store context, not a substitute for code

| ID | Path | Use |
| --- | --- | --- |
| X1 | `/cursor/stores/bc-84d14208-480a-4f81-80a5-da2fb626132f/docs/project-context.md` | Course framing: Web Services, Tunis Business School; MVP excludes trading, payments, price monitoring |
| X2 | Prior live audits in the project store | Historical context only. This preparation rechecked the live URLs listed above |

## Sources deliberately not used

- Invented interviews, surveys, or market visits. None were available.
- Invented AI-tool history. The student’s tool log was not in the repository.
- Secret files, tokens, Google client secrets, database URLs, and private user rows.
- Planned stock-management features. No finished stock branch was found.
