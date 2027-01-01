# State of the art

This note separates three layers: wholesale-market operations, appointment and dock software, and the web-service techniques used by MarchéLink. It does not invent a literature review beyond sources that were opened.

## Wholesale markets as logistics nodes

FAO’s wholesale-market material treats these markets as physical places that concentrate exchange, sorting, price formation, and information. Upgrade work has to consider infrastructure, logistics, governance, and local rules. [M6] [M7]

Tunisian rules place production markets in production zones and wholesale markets in consumption zones. National-interest wholesale markets need controlled access, parking, and storage or conservation space. [M5]

At Bir El Kassaa, official public digital services found in this preparation are:

- SOTUMAG’s site, with hours and daily weighted average prices. [M1]
- ONAGRI mercuriales for the same market. [M2]
- Internal transaction software described in the 2025 activity report, covering invoicing, quantity, weight, and price. [M4]

No official public page found here offers buyers or sellers a request, review, and time-slot workflow of the MarchéLink kind.

## Appointment and dock scheduling products

Commercial products already sell time-slot booking for warehouses and wholesale logistics sites. Official product pages describe:

- Goramp: wholesale logistics with time-slot management and yard management. [P1]
- Trimble Time Slot Management: dock scheduling, carrier booking, and status records. [P2]
- myleo / dsc Slot Management: carriers and suppliers book loading or unloading slots. [P3]
- Conduit Dock Scheduling: booking rules, appointments, and notifications. [P4]
- Terminal carrier appointments: carrier self-booking tied to yard and dock operations. [P5]

These products are enterprise yard tools. Their pages do not say they are used at Bir El Kassaa. Vendor performance percentages on those pages are marketing claims and should not be reused as independent evidence.

MarchéLink is closer to a small request-and-review API than to those yard platforms. It has admin-assigned slots and a conflict check. It does not implement carrier self-booking, yard tracking, or dock-door control. [C10] [R5]

## Web services and API documentation

MarchéLink is a Flask JSON API with Swagger/OpenAPI through Flasgger. Flask is a lightweight WSGI framework. [S7] [C1] [C20]

The live Swagger UI is reachable. The live OpenAPI document lists 27 paths and version `0.4.0`. [L5] [L6]

## Authentication standards used by the project

- OAuth 2.0 authorization-code grant: RFC 6749. [S1]
- PKCE: RFC 7636. S256 is the challenge method that does not expose the verifier in the authorization request. [S2]
- OAuth security best practice, RFC 9700, recommends PKCE for confidential clients as well as public clients. [S3]
- OpenID Connect Core 1.0 defines the ID token, `nonce`, issuer, audience, and expiry checks. [S4]
- JWT: RFC 7519. MarchéLink issues its own JWT after login. [S5] [C13]
- Google’s web-server OAuth documentation describes the authorization-code flow for server-side apps. [S6]

The project documentation maps its Google flow onto RFC 6749 and records that the implicit grant is not used. [C24]

## Maps, weather, and holiday data

- Leaflet is an open-source JavaScript map library. The frontend loads Leaflet 1.9.4 from unpkg. [S10] [C30]
- EOxCloudless provides cloud-free Sentinel-2 mosaics. For 2018–2025 layers, non-commercial use, including university projects, is under CC BY-NC-SA 4.0, with required attribution. [S11] [S12]
- Open-Meteo documents a forecast API that can return daily values for a latitude and longitude. [S8]
- Nager.Date documents `GET /api/v4/Holidays/{countryCode}/{year}`. API v3 is documented as ending on 31 January 2027. MarchéLink already calls the v4 Tunisia URL. [S9] [C17] [L15]

## Hosting pieces used by the live branch

- Render free web services spin down after 15 minutes without inbound traffic, and the filesystem is ephemeral. [S13] [H1]
- Neon provides managed Postgres. [S14] [H3]
- Cloudflare Pages hosts static sites. [S15] [L1]

## Gap between the state of the art and this MVP

The literature and product pages show that wholesale markets need logistics coordination, and that appointment software exists for industrial sites. They do not show that Bir El Kassaa currently lacks a digital process, or that MarchéLink has been accepted by the market. **Needs real-market validation.**

Stock management, payments, and trading are outside the current MVP. No finished stock implementation was found. [X1] [R4]
