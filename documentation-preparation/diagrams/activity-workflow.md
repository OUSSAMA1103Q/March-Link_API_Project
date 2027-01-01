# Activity and workflow draft

Status: draft of the implemented request lifecycle. Rules are student MVP assumptions.

```mermaid
flowchart TD
  A[Buyer or seller creates request] --> B[status submitted]
  B --> C{Admin decision}
  C -->|reject with reason| D[status rejected]
  C -->|approve| E[status approved]
  B --> F{Owner cancel?}
  F -->|yes, only while submitted| G[status cancelled]
  E --> H[Admin assigns date and time slot]
  H --> I{Catalog ids sent?}
  I -->|yes| J{Building and habata available?}
  J -->|no| K[409 unavailable]
  J -->|yes| L[Hold catalog rows]
  I -->|no, free text allowed| M[Store location and habata text]
  L --> N{Same date slot location already scheduled?}
  M --> N
  N -->|yes and location set| O[409 conflict]
  N -->|no| P[status scheduled]
  P --> Q[Admin start]
  Q --> R[status in_progress]
  R --> S[Admin complete]
  S --> T[status completed]
  T --> U[Free held building and habata]
  P --> V[Holiday date?]
  V -->|yes| W[Warn only, do not block]
```

## Notes that must stay on the final figure

- `under_review` is unused.
- Rejected and cancelled requests cannot be started.
- Completing requires `in_progress`.
- Catalog hold lasts until complete or reassignment.
- These transitions are in `backend/resources/admin.py`, `backend/resources/requests.py`, and `backend/assignment.py`.
- Market confirmation is still missing.
