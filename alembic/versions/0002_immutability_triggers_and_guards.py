"""Database-enforced ADR-018 immutability triggers and DataImportJob lifecycle guards.

Revision ID: 0002_immutability_triggers_and_guards
Revises: 0001_initial_market_data_schema
Create Date: 2026-12-22

Note: Downgrading this migration removes ADR-018 immutability protections and is
prohibited in production once protected historical data exists (OD-2.6-10).
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_immutability_triggers_and_guards"
down_revision: str | None = "0001_initial_market_data_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "quantlab"

IMMUTABLE_TABLES = (
    "datasets",
    "ohlcv_observations",
    "fx_rates",
    "data_quality_issues",
    "provenance_records",
    "validation_results",
    "validation_run_summaries",
)


def upgrade() -> None:
    # 1. Generic immutable / append-only rejection trigger
    op.execute(
        sa.text(
            f"""
            CREATE OR REPLACE FUNCTION {SCHEMA}.fn_reject_modification()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            BEGIN
                RAISE EXCEPTION 'ADR-018 violation: % is not permitted on immutable table %.%',
                    TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
                    USING ERRCODE = '55000';
            END;
            $$;
            """
        )
    )

    for table in IMMUTABLE_TABLES:
        op.execute(
            sa.text(
                f"""
                CREATE TRIGGER trg_{table}_immutable_row
                BEFORE UPDATE OR DELETE ON {SCHEMA}.{table}
                FOR EACH ROW
                EXECUTE FUNCTION {SCHEMA}.fn_reject_modification();
                """
            )
        )
        op.execute(
            sa.text(
                f"""
                CREATE TRIGGER trg_{table}_no_truncate
                BEFORE TRUNCATE ON {SCHEMA}.{table}
                FOR EACH STATEMENT
                EXECUTE FUNCTION {SCHEMA}.fn_reject_modification();
                """
            )
        )

    # 2. Controlled DataImportJob lifecycle + write-once dataset_id guard
    op.execute(
        sa.text(
            f"""
            CREATE OR REPLACE FUNCTION {SCHEMA}.fn_guard_data_import_job()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            BEGIN
                IF TG_OP = 'DELETE' THEN
                    RAISE EXCEPTION 'ADR-018 violation: DELETE is not permitted on %.%',
                        TG_TABLE_SCHEMA, TG_TABLE_NAME
                        USING ERRCODE = '55000';
                END IF;

                IF TG_OP = 'INSERT' THEN
                    IF NEW.status <> 'pending' THEN
                        RAISE EXCEPTION 'DataImportJob must be created in pending status, got %',
                            NEW.status
                            USING ERRCODE = '22023';
                    END IF;
                    RETURN NEW;
                END IF;

                -- TG_OP = 'UPDATE': protect immutable identity/creation columns
                IF NEW.id IS DISTINCT FROM OLD.id
                    OR NEW.provider_id IS DISTINCT FROM OLD.provider_id
                    OR NEW.file_name IS DISTINCT FROM OLD.file_name
                    OR NEW.file_hash IS DISTINCT FROM OLD.file_hash
                    OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key
                    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
                    RAISE EXCEPTION 'ADR-018 violation: immutable column modification on data_import_jobs'
                        USING ERRCODE = '55000';
                END IF;

                -- Write-once dataset_id: NULL -> valid UUID allowed once; immutable thereafter
                IF OLD.dataset_id IS NOT NULL AND NEW.dataset_id IS DISTINCT FROM OLD.dataset_id THEN
                    RAISE EXCEPTION 'ADR-018 violation: data_import_jobs.dataset_id is write-once'
                        USING ERRCODE = '55000';
                END IF;

                -- Controlled status transitions
                IF OLD.status = 'pending' AND NEW.status NOT IN ('running', 'failed') THEN
                    RAISE EXCEPTION 'Invalid DataImportJob transition: % -> %', OLD.status, NEW.status
                        USING ERRCODE = '55000';
                ELSIF OLD.status = 'running' AND NEW.status NOT IN ('running', 'completed', 'quarantined', 'failed') THEN
                    RAISE EXCEPTION 'Invalid DataImportJob transition: % -> %', OLD.status, NEW.status
                        USING ERRCODE = '55000';
                ELSIF OLD.status IN ('completed', 'quarantined', 'failed') THEN
                    RAISE EXCEPTION 'Invalid DataImportJob transition from terminal state: % -> %',
                        OLD.status, NEW.status
                        USING ERRCODE = '55000';
                END IF;

                -- Terminal states require completed_at
                IF NEW.status IN ('completed', 'quarantined', 'failed') AND NEW.completed_at IS NULL THEN
                    RAISE EXCEPTION 'Terminal DataImportJob state % requires completed_at', NEW.status
                        USING ERRCODE = '22023';
                END IF;

                RETURN NEW;
            END;
            $$;
            """
        )
    )

    op.execute(
        sa.text(
            f"""
            CREATE TRIGGER trg_data_import_jobs_guard
            BEFORE INSERT OR UPDATE OR DELETE ON {SCHEMA}.data_import_jobs
            FOR EACH ROW
            EXECUTE FUNCTION {SCHEMA}.fn_guard_data_import_job();
            """
        )
    )
    op.execute(
        sa.text(
            f"""
            CREATE TRIGGER trg_data_import_jobs_no_truncate
            BEFORE TRUNCATE ON {SCHEMA}.data_import_jobs
            FOR EACH STATEMENT
            EXECUTE FUNCTION {SCHEMA}.fn_reject_modification();
            """
        )
    )


def downgrade() -> None:
    # Prohibited in production once protected historical data exists (OD-2.6-10).
    op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_data_import_jobs_no_truncate ON {SCHEMA}.data_import_jobs"))
    op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_data_import_jobs_guard ON {SCHEMA}.data_import_jobs"))
    op.execute(sa.text(f"DROP FUNCTION IF EXISTS {SCHEMA}.fn_guard_data_import_job()"))
    for table in IMMUTABLE_TABLES:
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{table}_no_truncate ON {SCHEMA}.{table}"))
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{table}_immutable_row ON {SCHEMA}.{table}"))
    op.execute(sa.text(f"DROP FUNCTION IF EXISTS {SCHEMA}.fn_reject_modification()"))
