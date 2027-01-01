# Manuscript outline

This is an outline only. The LaTeX manuscript is not written here.

Suggested language: confirm with Oussama. The app UI is English; the market sources are French and Arabic; privacy and terms pages include French. [L1] [L2] [M1] [M4]

## Front matter

- Title: MarchéLink, a logistics coordination API for Bir El Kassaa
- Student name or team: **needs Oussama’s input**
- Course: Web Services, Tunis Business School, from the project brief [X1]
- Supervisor: **needs Oussama’s input**
- Submission email given for this preparation: `montassar.benmessaoud.tbs@gmail.com`
- Deadline: 15 January 2027

## 1. Introduction

- Coordination problem, stated as a student motivation, not as a measured market failure
- Scope: logistics requests, not trading
- What is implemented, what is live, what is assumed

Sources: `project-overview.md`, `motivation-and-market-research.md`

## 2. Market context

- SOTUMAG identity, hours, official price publication
- 2025 activity-report facts, quoted carefully
- Legal frame: Law 94-86 and Decree 98-1629
- Explicit statement that no interview was available unless Oussama provides one

## 3. State of the art and comparison

- FAO wholesale-market functions
- Industrial slot products as comparators
- Gap: no official public visit-request portal found

Sources: `state-of-the-art.md`, `comparative-analysis.md`

## 4. Requirements and assumptions

- Roles, request lifecycle, notifications
- Placeholder buildings and fake habata
- Out of scope: payments, trading, price monitoring, unfinished stock work

## 5. Architecture

- Browser, Flask API, database
- Separate `main` local shape from live Neon / Render / Pages shape
- External services

Diagram: `diagrams/system-architecture.md`, redrawn for the final figure

## 6. Data model

- Tables and relationships
- Alembic revisions
- Placeholder catalog

Diagrams: class and ER drafts, then final figures later

## 7. API and workflow

- Endpoint groups from the live OpenAPI list
- Status transitions
- Conflict and catalog hold rules, labelled as MVP assumptions

Diagrams: use case, activity, sequence drafts

## 8. Security and OAuth

- JWT, roles, hashing, CORS, rate limits
- Google authorization code, PKCE, ID-token checks
- What was tested, what was not completed live
- Safe Browsing finding, if still true at writing time

## 9. Implementation and tests

- `pytest` results: 53 on `main`, 54 on the deploy branch, as of this preparation
- Postman collection exists in `api-tests/` [R5]
- Live HTTP checks

## 10. Deployment

- Render, Neon, Cloudflare Pages
- `main` not merged with the deploy branch
- Free-plan limits
- What remains unverified

## 11. Results and limits

- What works
- Placeholder data
- No market validation
- Safe Browsing
- Google login completion
- Stock not finished

## 12. Conclusion and future work

- Market validation
- Official catalog data if the market provides it
- Stock only if it is actually finished later
- Do not promise unfinished work as done

## References

Use `sources-and-references.md`. Prefer official URLs.

## Annexes

- Local run commands from the README
- Live URLs
- Test command
- Assumption list from the README

## Writing rules for the later LaTeX pass

- Cite every figure.
- Keep `main` and live deploy separate.
- Do not include secrets or user data.
- Do not write the manuscript in this preparation branch beyond this outline, unless a later task asks for it.
