# Project overview

Status of this note: research preparation, not the manuscript.

## Identity

MarchéLink is a student Web Services project for Tunis Business School. It coordinates bring-and-collect logistics requests for the Bir El Kassaa wholesale market. It is not a trading marketplace, a payment system, or a price board. [X1] [R5] [C30]

The live public description on the hosted frontend says the app helps buyers, sellers, and market staff coordinate those requests. [L1] [C30]

## Two code lines that must stay separate

| Line | Commit | What it is |
| --- | --- | --- |
| `main` | `ecd9090` [R2] | Latest default branch. Contains the logistics MVP and Google sign-in. Its README and `docs/deployment.md` still say the project has not been deployed. [R5] [C25] |
| `feature/cloud-deployment` | `7d6b41c` [R3] | Unmerged branch that holds hosted settings, privacy and terms pages, and deploy notes. [R8] [R9] |

A stock-management branch was described as in progress. GitHub listed no such branch on 1 January 2027. `git grep` on `main` and `feature/cloud-deployment` found no stock-management feature. Stock features must not be described as completed. [R4]

## What the implementation does

Implemented on `main`, covered by 53 passing tests in this preparation [T1]:

- Register and log in as buyer or seller. Public registration cannot create an admin. [C8] [R5]
- JWT session, 8-hour access token. [C13] [R5]
- Google sign-in with authorization code, PKCE, and ID-token checks. [C9] [C12] [C24]
- Create, list, and read logistics requests. [C11]
- Admin approve, reject, assign, start, complete. Owner cancel while `submitted`. [C10] [R5]
- Placeholder buildings `P-01` to `P-06` and fake habata teams. [C18]
- Map, Open-Meteo forecast, Tunisian holiday warning. [C16] [C17] [C29]
- In-app notifications. [C6] [R5]
- Browser frontend that calls the API. [C26]

## What is live

The live hosts answer, and they follow `feature/cloud-deployment`, not `main`. [H1] [L1] [L4] [L7]

| Piece | URL | This preparation |
| --- | --- | --- |
| Frontend | https://marchelink.pages.dev | HTTP 200 [L1] |
| Privacy | https://marchelink.pages.dev/privacy | HTTP 200 [L2] |
| Terms | https://marchelink.pages.dev/terms | HTTP 200 [L3] |
| API | https://marchelink-api-x5ai.onrender.com | HTTP 200, version 0.4.0 [L4] |
| Swagger | https://marchelink-api-x5ai.onrender.com/apidocs | HTTP 200 [L5] |
| Database | Neon project `marchelink` | Tables present; Alembic head `8f3c1a90b2d4` [H3] [H4] [H6] |

Render’s live API deploy is commit `0cdeb48`, not the later frontend-only commits `0fa034b` and `7d6b41c`. Those later commits changed Pages files and docs. [H2] [R3]

## Assumptions that remain open

The README states that workflow rules, building numbers, map positions, and habata names are student assumptions or placeholders. They are not confirmed Bir El Kassaa rules. [R5] [C18] [C30]

SOTUMAG’s 2025 report names market participants as fruit and vegetable sales agents, fish sales agents, date traders, suppliers, the labour mutual society, retailers, and control bodies. It does not define “habata” or MarchéLink’s buyer/seller/admin workflow. [M4]

## Out of scope on current `main`

Price monitoring, buying and selling, payments, fraud detection, and AI forecasting are outside the agreed MVP. [X1] Email, SMS, and trading stay outside the current status notes. [R6]

## Academic deliverables still missing

This folder prepares research only. The final LaTeX manuscript, slides, final class diagram, and screen recording are not written here. See `manuscript-outline.md`, `presentation-outline.md`, and `recording-plan.md`.
