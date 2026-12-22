"""Environment-gated least-privilege grants for ``quantlab_app`` runtime role (OD-2.6-01).

Revision ID: 0003_role_privileges
Revises: 0002_immutability_triggers_and_guards
Create Date: 2026-12-22

IMPORTANT: No passwords are embedded in this migration. Infrastructure bootstrap
must create the roles before enabling ``QUANTLAB_APPLY_ROLE_GRANTS=true``.
"""

from collections.abc import Sequence
import os

from alembic import op
import sqlalchemy as sa

revision: str = "0003_role_privileges"
down_revision: str | None = "0002_immutability_triggers_and_guards"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "quantlab"
APP_ROLE = "quantlab_app"

REFERENCE_TABLES = (
    "exchanges",
    "markets",
    "instruments",
    "data_providers",
    "data_sources",
    "currency_pairs",
)

IMMUTABLE_TABLES = (
    "datasets",
    "ohlcv_observations",
    "fx_rates",
    "data_quality_issues",
    "provenance_records",
    "validation_results",
    "validation_run_summaries",
)


def _should_apply_grants() -> bool:
    return os.getenv("QUANTLAB_APPLY_ROLE_GRANTS", "").strip().lower() in {"1", "true", "yes"}


def upgrade() -> None:
    if not _should_apply_grants():
        return

    # Revoke broad public access on schema
    op.execute(sa.text(f"REVOKE ALL ON SCHEMA {SCHEMA} FROM PUBLIC"))
    op.execute(sa.text(f"GRANT USAGE ON SCHEMA {SCHEMA} TO {APP_ROLE}"))

    # Reference tables: runtime reads (admin/seed manages writes out-of-band)
    for table in REFERENCE_TABLES:
        op.execute(sa.text(f"REVOKE ALL ON TABLE {SCHEMA}.{table} FROM {APP_ROLE}"))
        op.execute(sa.text(f"GRANT SELECT ON TABLE {SCHEMA}.{table} TO {APP_ROLE}"))

    # Immutable & append-only tables: SELECT + INSERT only (no UPDATE/DELETE/TRUNCATE)
    for table in IMMUTABLE_TABLES:
        op.execute(sa.text(f"REVOKE ALL ON TABLE {SCHEMA}.{table} FROM {APP_ROLE}"))
        op.execute(sa.text(f"GRANT SELECT, INSERT ON TABLE {SCHEMA}.{table} TO {APP_ROLE}"))

    # DataImportJob: controlled mutable (SELECT/INSERT/UPDATE; no DELETE/TRUNCATE)
    op.execute(sa.text(f"REVOKE ALL ON TABLE {SCHEMA}.data_import_jobs FROM {APP_ROLE}"))
    op.execute(
        sa.text(f"GRANT SELECT, INSERT, UPDATE ON TABLE {SCHEMA}.data_import_jobs TO {APP_ROLE}")
    )


def downgrade() -> None:
    if not _should_apply_grants():
        return
    for table in (*REFERENCE_TABLES, *IMMUTABLE_TABLES, "data_import_jobs"):
        op.execute(sa.text(f"REVOKE ALL ON TABLE {SCHEMA}.{table} FROM {APP_ROLE}"))
    op.execute(sa.text(f"REVOKE USAGE ON SCHEMA {SCHEMA} FROM {APP_ROLE}"))
