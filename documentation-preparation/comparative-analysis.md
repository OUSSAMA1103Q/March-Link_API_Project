# Comparative analysis

Comparison is limited to systems whose official pages were opened, plus the official Bir El Kassaa information channels. MarchéLink is compared as a student MVP, not as a market product.

## Comparison set

| System | What the official source says it does | Source |
| --- | --- | --- |
| SOTUMAG public site | Market identity, hours, daily weighted average prices | [M1] |
| ONAGRI | Daily and monthly price monitoring for Bir El Kassaa | [M2] |
| SOTUMAG internal transaction software | Invoicing, quantity, weight, price, levies, supplier invoices | [M4] |
| Goramp | Wholesale logistics, time-slot and yard management | [P1] |
| Trimble Time Slot Management | Dock appointment scheduling and status records | [P2] |
| myleo / dsc | Truck slot booking against docks, gates, and teams | [P3] |
| MarchéLink | Buyer or seller logistics request; admin review, slot, placeholder building, fake habata; notifications; map; weather; holiday warning | [R5] [C1] |

## Criteria

| Criterion | Official market channels | Industrial slot products | MarchéLink today |
| --- | --- | --- | --- |
| Price publication | Yes, SOTUMAG and ONAGRI | Not the core of the opened pages | Out of MVP scope [X1] |
| Trade invoicing | Yes, internal SOTUMAG software [M4] | Not assessed here | Out of scope |
| Request a bring or collect visit | Not found on public official pages | Carrier or supplier books a slot on the opened product pages | Implemented: owner creates a request [C11] |
| Admin review before a slot | Not documented in the opened market pages | Facility rules control booking on the product pages | Implemented: admin approve or reject, then assign [C10] |
| Conflict on date, slot, and location | Not documented for Bir El Kassaa | Capacity and dock rules on product pages | Implemented for scheduled requests when a location is set [C10] [R5] |
| Named buildings and handling teams | Report lists halls and shops [M4] | Docks, gates, teams on product pages | Placeholder `P-01`–`P-06` and fake habata only [C18] [H7] |
| Map of the site | Not assessed as an official SOTUMAG map | Yard visibility on some product pages | Leaflet map with placeholder markers [C29] |
| Weather for the visit date | Not part of the opened market pages | Not the core of the opened pages | Open-Meteo integration in code [C16]; live call from this environment returned 429 [L16] |
| Public holiday warning | Not part of the opened market pages | Not the core of the opened pages | Nager.Date warning; scheduling is not blocked [C17] [R5] |
| Account roles | Not comparable | Enterprise authentication on some product pages | buyer, seller, admin; Google optional [C8] [C24] |
| Live student deployment | Not applicable | Commercial hosted products | Pages + Render + Neon verified at HTTP level [L1] [L4] [H3] |
| Market acceptance | Official operator systems exist | Commercial customers claimed by vendors | No market acceptance evidence. **Needs real-market validation** |

## Where MarchéLink is narrower

Industrial slot products describe self-service booking, capacity rules, and yard visibility. [P1] [P2] [P3] MarchéLink lets the requester propose a date and preferred slot, then an admin assigns the schedule. Buyers and sellers do not choose a building or habata team. [R5]

SOTUMAG’s public digital offer found here is price publication, not visit coordination. [M1] [M2]

## Where MarchéLink should not be compared as equal

- It is a course MVP with fake catalog data. [C18]
- Workflow rules are labelled as assumptions in the API and the frontend. [C1] [C30]
- The live API host is currently listed by Google Safe Browsing as having some unsafe pages. That is a deployment risk the industrial products’ marketing pages do not address for this student host. [L13]
- Stock management is not implemented on the inspected branches. [R4]

## Fair claim for the manuscript

MarchéLink can be presented as a small coordination prototype that sits beside, and does not replace, official price publication and the market’s internal invoicing software. A claim that it improves market operations needs evidence that this preparation does not have.
