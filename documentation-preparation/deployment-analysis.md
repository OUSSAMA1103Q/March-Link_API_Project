# Deployment analysis

`main` and the live hosts are different. The manuscript must say which one it describes.

## `main` — configuration only

On `main`:

- README: “Nothing in this repository is a live deploy.” [R5]
- `docs/deployment.md`: “Nothing has been deployed.” [C25]
- `PROJECT_STATUS.md`: no Render, Neon, or Pages deploy. [R6]
- `render.yaml` is a later-host sketch. [C31]
- Frontend config defaults to localhost. [C27]

Those files are stale relative to the live hosts, but they are accurate as a description of `main` itself: `main` is not the branch Render is running. [H1]

## `feature/cloud-deployment` — live branch, not merged

Open PR 4, not merged. [R9]

Recorded live addresses on that branch match the URLs checked here. [D3] [L1] [L4]

### Render API — implemented and verified at service and HTTP level

- Service `marchelink-api`, free plan, Frankfurt, not suspended. [H1]
- Branch setting: `feature/cloud-deployment`. [H1]
- Live deploy commit `0cdeb48`, finished 1 January 2027 22:20 Africa/Tunis. [H2]
- Start: `bash start.sh` → migrate, then Gunicorn on `0.0.0.0:$PORT`. [D2] [H1]
- `GET /` and Swagger returned 200. [L4] [L5]
- Google Search Console verification file returned 200. [L12]

GitHub head of the branch is `7d6b41c`. Commits after `0cdeb48` changed Pages files and docs, not the live API commit. [H2] [R3]

Free-plan limits from Render docs: spin down after 15 minutes idle; ephemeral filesystem. [S13] This preparation did not time a cold start.

### Neon — implemented and verified at schema level

- Project `marchelink` exists. [H3]
- Expected tables exist. [H4]
- Alembic head `8f3c1a90b2d4`. [H6]
- Six placeholder buildings. [H7]

Connection strings were not copied.

### Cloudflare Pages — implemented and verified at HTTP level

- https://marchelink.pages.dev returned 200. [L1]
- Hosted config points at the Render API. [L7]
- Privacy and terms returned 200. [L2] [L3]
- Prior deploy notes say Pages is a Direct Upload project, so a git push alone does not publish the frontend. That hosting detail was not re-opened in the Cloudflare console in this preparation. [X2]

### CORS and Google start — partially verified

- CORS from the Pages origin succeeded. [L10]
- Google start redirected to Google. [L9]
- Completed Google login was not tested. [L9]
- Safe Browsing still flags the Render host. [L13]

## What “deployed” may and may not mean in the manuscript

May say:

- A live frontend, API, Swagger, privacy page, and terms page answered on 1 January 2027.
- The live API is served from `feature/cloud-deployment`, not from `main`.
- Neon holds the migrated schema and placeholder buildings.

May not say:

- That `main` is deployed.
- That Google login is proven end to end.
- That Safe Browsing is clear for the API host.
- That stock management is deployed.
- That the market uses the live site.

## Local deploy artefacts still in the repo

Docker Compose files exist for a local container run. [R5] They are not the live host.

## Open deployment issues

- Merge status: deploy branch not merged. [R9]
- `main` documentation still denies the live deploy. [R5]
- Safe Browsing listing on the API host. [L13]
- Google login completion. [L9]
- Free Render sleep. [S13]
- Stock branch unfinished or absent. [R4]
