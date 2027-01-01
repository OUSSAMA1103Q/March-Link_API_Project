# Missing information

Items below block a complete academic manuscript. They are not filled with guesses.

## Needs Oussama’s input

1. Full student name or team names, and whether the work is individual.
2. Supervisor name and exact course title if it differs from “Web Services, Tunis Business School.”
3. Manuscript and slide language: English, French, or bilingual.
4. Whether the submitted system should be described as the live deploy, the `main` branch, or both.
5. Whether `feature/cloud-deployment` will be merged before 15 January 2027.
6. Whether a stock-management branch exists locally or under another name. GitHub had no such branch on 1 January 2027.
7. Whether any market visit, phone call, or written confirmation happened.
8. The real meaning of “habata” at Bir El Kassaa, if known.
9. Official building names or a map, if the market provided them.
10. Which AI tools were used, and for which tasks.
11. Demo account plan for the presentation, without putting passwords in the manuscript.
12. Whether Google OAuth consent is in testing or production, and whether a completed live login has succeeded for the student.
13. Whether a Safe Browsing review was requested, and the current result on presentation day.
14. Exact presentation date and duration.
15. Whether the professor requires a specific outline, page limit, or diagram notation.

## Needs more implementation or verification

- Completed live Google login, callback, and return to Pages. Start redirect works. [L9]
- Live weather through the deployed API, after Open-Meteo rate limiting eases. [L16]
- Safe Browsing clearance for the Render host. [L13]
- Update `main` docs that still say nothing is deployed, if `main` is the submitted branch. [R5]
- Stock management, if it is required. Not present on inspected branches. [R4]
- Later Alembic revision if the schema changes. [H6]

## Needs real-market validation

- Who may submit a logistics request.
- Who assigns slots, buildings, and handling teams.
- Real time slots versus published opening hours. [M1]
- Whether a public holiday closes the market. The app only warns. [R5]
- Whether placeholder halls `P-01` to `P-06` should be replaced. The 2025 report lists six fruit and vegetable halls, but that does not prove the placeholder numbers match those halls. [M4] [C18]
- Whether MarchéLink is wanted by SOTUMAG or by market users.

## Official pages that could not be fully read here

- Ministry of Commerce SOTUMAG page: fetch failed from this environment. [M8]
- JORT fetch later succeeded for Decree 98-1629. [M5]

## Not missing, but easy to misstate

- Live URLs currently answer. That is not the same as `main` being deployed.
- Tests pass locally. That is not market validation.
- SOTUMAG scale figures describe the market, not MarchéLink usage.
