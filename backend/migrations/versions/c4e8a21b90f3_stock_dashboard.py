"""Add configurable sections, catalogue, and stock tables

Revision ID: c4e8a21b90f3
Revises: 8f3c1a90b2d4
Create Date: 2027-01-01 22:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "c4e8a21b90f3"
down_revision = "8f3c1a90b2d4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "market_sections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("rules_json", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("market_sections", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_market_sections_code"), ["code"], unique=True)

    op.create_table(
        "catalog_units",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("label", sa.String(length=40), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("catalog_units", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_catalog_units_code"), ["code"], unique=True)

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("section_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["section_id"], ["market_sections.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_products_code"), ["code"], unique=True)
        batch_op.create_index(batch_op.f("ix_products_name"), ["name"], unique=False)

    with op.batch_alter_table("buildings", schema=None) as batch_op:
        batch_op.add_column(sa.Column("section_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_buildings_section_id", "market_sections", ["section_id"], ["id"]
        )

    with op.batch_alter_table("habata_teams", schema=None) as batch_op:
        batch_op.add_column(sa.Column("max_concurrent_jobs", sa.Integer(), nullable=True))

    with op.batch_alter_table("logistics_requests", schema=None) as batch_op:
        batch_op.add_column(sa.Column("product_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("section_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("stock_state", sa.String(length=20), nullable=True))
        batch_op.create_index(batch_op.f("ix_logistics_requests_product_id"), ["product_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_logistics_requests_section_id"), ["section_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_logistics_requests_product_id", "products", ["product_id"], ["id"]
        )
        batch_op.create_foreign_key(
            "fk_logistics_requests_section_id", "market_sections", ["section_id"], ["id"]
        )

    op.create_table(
        "stock_balances",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("building_id", sa.Integer(), nullable=True),
        sa.Column("location_key", sa.String(length=40), nullable=False),
        sa.Column("physical_qty", sa.Float(), nullable=False),
        sa.Column("reserved_qty", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["building_id"], ["buildings.id"]),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_key"),
    )
    with op.batch_alter_table("stock_balances", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_stock_balances_product_id"), ["product_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_balances_building_id"), ["building_id"], unique=False)

    op.create_table(
        "stock_reservations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.ForeignKeyConstraint(["request_id"], ["logistics_requests.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )

    op.create_table(
        "stock_reservation_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reservation_id", sa.Integer(), nullable=False),
        sa.Column("balance_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["balance_id"], ["stock_balances.id"]),
        sa.ForeignKeyConstraint(["reservation_id"], ["stock_reservations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("stock_reservation_lines", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_stock_reservation_lines_reservation_id"),
            ["reservation_id"],
            unique=False,
        )

    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=80), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("building_id", sa.Integer(), nullable=True),
        sa.Column("section_id", sa.Integer(), nullable=True),
        sa.Column("request_id", sa.Integer(), nullable=True),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("movement_type", sa.String(length=30), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("physical_before", sa.Float(), nullable=False),
        sa.Column("physical_after", sa.Float(), nullable=False),
        sa.Column("reserved_before", sa.Float(), nullable=False),
        sa.Column("reserved_after", sa.Float(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["building_id"], ["buildings.id"]),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.ForeignKeyConstraint(["request_id"], ["logistics_requests.id"]),
        sa.ForeignKeyConstraint(["section_id"], ["market_sections.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    with op.batch_alter_table("stock_movements", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_stock_movements_product_id"), ["product_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_movements_building_id"), ["building_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_movements_section_id"), ["section_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_movements_request_id"), ["request_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_movements_movement_type"), ["movement_type"], unique=False)
        batch_op.create_index(batch_op.f("ix_stock_movements_created_at"), ["created_at"], unique=False)


def downgrade():
    with op.batch_alter_table("stock_movements", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_stock_movements_created_at"))
        batch_op.drop_index(batch_op.f("ix_stock_movements_movement_type"))
        batch_op.drop_index(batch_op.f("ix_stock_movements_request_id"))
        batch_op.drop_index(batch_op.f("ix_stock_movements_section_id"))
        batch_op.drop_index(batch_op.f("ix_stock_movements_building_id"))
        batch_op.drop_index(batch_op.f("ix_stock_movements_product_id"))
    op.drop_table("stock_movements")

    with op.batch_alter_table("stock_reservation_lines", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_stock_reservation_lines_reservation_id"))
    op.drop_table("stock_reservation_lines")
    op.drop_table("stock_reservations")

    with op.batch_alter_table("stock_balances", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_stock_balances_building_id"))
        batch_op.drop_index(batch_op.f("ix_stock_balances_product_id"))
    op.drop_table("stock_balances")

    with op.batch_alter_table("logistics_requests", schema=None) as batch_op:
        batch_op.drop_constraint("fk_logistics_requests_section_id", type_="foreignkey")
        batch_op.drop_constraint("fk_logistics_requests_product_id", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_logistics_requests_section_id"))
        batch_op.drop_index(batch_op.f("ix_logistics_requests_product_id"))
        batch_op.drop_column("stock_state")
        batch_op.drop_column("section_id")
        batch_op.drop_column("product_id")

    with op.batch_alter_table("habata_teams", schema=None) as batch_op:
        batch_op.drop_column("max_concurrent_jobs")

    with op.batch_alter_table("buildings", schema=None) as batch_op:
        batch_op.drop_constraint("fk_buildings_section_id", type_="foreignkey")
        batch_op.drop_column("section_id")

    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_products_name"))
        batch_op.drop_index(batch_op.f("ix_products_code"))
    op.drop_table("products")

    with op.batch_alter_table("catalog_units", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_catalog_units_code"))
    op.drop_table("catalog_units")

    with op.batch_alter_table("market_sections", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_market_sections_code"))
    op.drop_table("market_sections")
