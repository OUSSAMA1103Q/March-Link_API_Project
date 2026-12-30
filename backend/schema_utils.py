"""Keep local SQLite tables usable when a start uses db.create_all().

create_all() adds missing tables. It does not add columns to tables that
already exist, so this helper adds the assignment foreign keys when needed.
The initial Flask-Migrate revision already includes those columns.
"""

from sqlalchemy import inspect, text

from db import db


def ensure_assignment_columns():
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    if "logistics_requests" not in tables:
        return

    columns = {column["name"] for column in inspector.get_columns("logistics_requests")}
    statements = []
    if "assigned_building_id" not in columns:
        statements.append(
            "ALTER TABLE logistics_requests ADD COLUMN assigned_building_id INTEGER"
        )
    if "assigned_habata_id" not in columns:
        statements.append(
            "ALTER TABLE logistics_requests ADD COLUMN assigned_habata_id INTEGER"
        )
    if not statements:
        return

    with db.engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
