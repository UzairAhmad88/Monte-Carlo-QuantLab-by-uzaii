"""Add FX rate audit columns and partial eligible unique indexes (Step 2.8).

Revision ID: 0004_fx_rate_audit_cols
Revises: 0003_role_privileges
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0004_fx_rate_audit_cols"
down_revision: str | None = "0003_role_privileges"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "quantlab"


def upgrade() -> None:
    op.add_column(
        "fx_rates",
        sa.Column("source_row_number", sa.Integer(), nullable=False, server_default="1"),
        schema=SCHEMA,
    )
    op.add_column(
        "fx_rates",
        sa.Column("session_date", sa.Date(), nullable=True),
        schema=SCHEMA,
    )
    op.add_column(
        "fx_rates",
        sa.Column("disposition", sa.Text(), nullable=False, server_default="accepted"),
        schema=SCHEMA,
    )
    op.add_column(
        "fx_rates",
        sa.Column(
            "issue_codes",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        schema=SCHEMA,
    )
    op.alter_column("fx_rates", "ts_utc", nullable=True, schema=SCHEMA)

    op.drop_constraint("uq_fx_rates_dataset_pair_ts_utc", "fx_rates", schema=SCHEMA, type_="unique")
    op.create_check_constraint(
        "source_row_number_positive", "fx_rates", "source_row_number >= 1", schema=SCHEMA
    )
    op.create_check_constraint(
        "disposition",
        "fx_rates",
        "disposition IN ('accepted','warning','quarantined','rejected')",
        schema=SCHEMA,
    )
    op.create_index(
        "ix_fx_rates_dataset_source_row",
        "fx_rates",
        ["dataset_id", "source_row_number"],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_fx_rates_dataset_session_date",
        "fx_rates",
        ["dataset_id", "session_date"],
        schema=SCHEMA,
        postgresql_where=sa.text("session_date IS NOT NULL"),
    )
    op.create_index(
        "uq_fx_rates_eligible_ts_utc",
        "fx_rates",
        ["dataset_id", "currency_pair_id", "ts_utc"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text("ts_utc IS NOT NULL AND disposition IN ('accepted','warning')"),
    )
    op.create_index(
        "uq_fx_rates_eligible_null_ts_session_date",
        "fx_rates",
        ["dataset_id", "currency_pair_id", "session_date"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text(
            "ts_utc IS NULL AND session_date IS NOT NULL AND disposition IN ('accepted','warning')"
        ),
    )


def downgrade() -> None:
    op.drop_index("uq_fx_rates_eligible_null_ts_session_date", table_name="fx_rates", schema=SCHEMA)
    op.drop_index("uq_fx_rates_eligible_ts_utc", table_name="fx_rates", schema=SCHEMA)
    op.drop_index("ix_fx_rates_dataset_session_date", table_name="fx_rates", schema=SCHEMA)
    op.drop_index("ix_fx_rates_dataset_source_row", table_name="fx_rates", schema=SCHEMA)
    op.drop_constraint("disposition", "fx_rates", schema=SCHEMA, type_="check")
    op.drop_constraint("source_row_number_positive", "fx_rates", schema=SCHEMA, type_="check")
    op.create_unique_constraint(
        "uq_fx_rates_dataset_pair_ts_utc",
        "fx_rates",
        ["dataset_id", "currency_pair_id", "ts_utc"],
        schema=SCHEMA,
    )
    op.alter_column("fx_rates", "ts_utc", nullable=False, schema=SCHEMA)
    op.drop_column("fx_rates", "issue_codes", schema=SCHEMA)
    op.drop_column("fx_rates", "disposition", schema=SCHEMA)
    op.drop_column("fx_rates", "session_date", schema=SCHEMA)
    op.drop_column("fx_rates", "source_row_number", schema=SCHEMA)
