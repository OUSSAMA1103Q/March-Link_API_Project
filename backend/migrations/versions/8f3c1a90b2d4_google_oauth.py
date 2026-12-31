"""Add Google subject and OAuth login tables

Revision ID: 8f3c1a90b2d4
Revises: 6970560f62ae
Create Date: 2026-12-31 23:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "8f3c1a90b2d4"
down_revision = "6970560f62ae"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("google_sub", sa.String(length=255), nullable=True))
        batch_op.create_index(batch_op.f("ix_users_google_sub"), ["google_sub"], unique=True)

    op.create_table(
        "oauth_login_attempts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(length=128), nullable=False),
        sa.Column("nonce", sa.String(length=128), nullable=False),
        sa.Column("code_verifier", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("oauth_login_attempts", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_oauth_login_attempts_state"), ["state"], unique=True)

    op.create_table(
        "oauth_pending_logins",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticket_hash", sa.String(length=64), nullable=False),
        sa.Column("purpose", sa.String(length=20), nullable=False),
        sa.Column("google_sub", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("oauth_pending_logins", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_oauth_pending_logins_ticket_hash"), ["ticket_hash"], unique=True
        )
        batch_op.create_index(
            batch_op.f("ix_oauth_pending_logins_google_sub"), ["google_sub"], unique=False
        )


def downgrade():
    with op.batch_alter_table("oauth_pending_logins", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_oauth_pending_logins_google_sub"))
        batch_op.drop_index(batch_op.f("ix_oauth_pending_logins_ticket_hash"))
    op.drop_table("oauth_pending_logins")

    with op.batch_alter_table("oauth_login_attempts", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_oauth_login_attempts_state"))
    op.drop_table("oauth_login_attempts")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_users_google_sub"))
        batch_op.drop_column("google_sub")
