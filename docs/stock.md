# Stock, catalogue, and admin intelligence

This note describes the stock extension. Workflow and market rules remain assumptions until Bir El Kassaa confirms them.

## What is tracked

- Configurable market sections, seeded with fruit/vegetables and fish labels
- Catalogue units and products
- Stock at product, building, section, and market level: physical, reserved, available, expected incoming
- Append-only movement history

Stock changes only when a logistics request has a catalogue `product_id`. Older free-text requests keep the previous lifecycle and do not move stock.

## Movement rules

These are student implementation rules, not confirmed market operations.

1. Bring completion increases physical stock at the assigned building, or at the unassigned market location when no building was assigned.
2. Collect approval reserves available stock. If available stock is short, approval returns 409 and the request stays `submitted`.
3. Collect completion decreases physical and reserved stock.
4. Reject or cancel releases a held reservation once. The current request lifecycle still allows reject and cancel only while the request is `submitted`, so a reservation is normally created later, at approval.
5. Repeating a movement with the same idempotency key does not change stock again.
6. Stock cannot go negative, and reserved quantity cannot exceed physical quantity.

PostgreSQL uses transactions and `SELECT … FOR UPDATE` on the request and stock rows. SQLite tests cover the business rules. They are not used as proof of row locking.

## Intelligence

Admin figures:

- supply: completed catalogue bring quantity
- demand: open catalogue collect quantity
- in stock, reserved, available
- expected supply: catalogue bring requests that are approved, scheduled, or in progress
- shortage: `max(0, demand - available - expected supply)`

A shortage alert is raised when shortage is greater than zero.

## Habata

Habata availability is workload-based. Workload counts scheduled and in-progress assignments. `max_concurrent_jobs` is optional. A null cap does not invent a one-job-per-slot rule or a fixed team count. Buildings stay exclusive while a scheduled or in-progress request holds them.

## Migration

From `backend/`:

```bash
flask db upgrade
```

Revision `c4e8a21b90f3` adds the new tables and nullable columns. Existing users and requests stay in place. `flask db downgrade 8f3c1a90b2d4` removes the stock revision.

Local `flask run` can still use `db.create_all()`. `ensure_stock_columns()` adds the new columns when an older SQLite file already has the earlier tables.

## Assumptions that stay open

- Mandataire is documented as a market actor, not a login role
- Section hours, fish-market hours, cold storage, and habata capacity are not hardcoded
- Inventory is not imported from an external API
