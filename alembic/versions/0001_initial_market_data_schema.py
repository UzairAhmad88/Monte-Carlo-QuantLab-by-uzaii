"""Initial PostgreSQL market-data schema inside dedicated ``quantlab`` schema.

Revision ID: 0001_initial_market_data_schema
Revises: None
Create Date: 2026-12-22

Note: Downgrade is permitted ONLY on empty/disposable databases. Production
migration policy is forward-only once protected historical data exists (OD-2.6-10).
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_market_data_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "quantlab"


def _pos_finite(col: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(
        f"{col} > 0 AND {col} <> 'NaN'::numeric "
        f"AND {col} <> 'Infinity'::numeric AND {col} <> '-Infinity'::numeric",
        name=name,
    )


def upgrade() -> None:
    op.execute(sa.text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))

    # 1. Reference tables
    op.create_table(
        "exchanges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.Column("calendar_id", sa.Text(), nullable=False),
        schema=SCHEMA,
    )

    op.create_table(
        "markets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column(
            "exchange_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.exchanges.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("trading_convention", sa.Text(), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_markets_exchange_id", "markets", ["exchange_id"], schema=SCHEMA)

    op.create_table(
        "instruments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("asset_class", sa.Text(), nullable=False),
        sa.Column(
            "market_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.markets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("quote_currency", sa.Text(), nullable=False),
        sa.Column("price_precision", sa.Integer(), nullable=True),
        sa.Column("tick_size", sa.Numeric(64, 18), nullable=True),
        sa.Column("exchange_timezone", sa.Text(), nullable=True),
        sa.Column("calendar_id", sa.Text(), nullable=True),
        sa.Column("provider_symbol", sa.String(64), nullable=True),
        sa.Column("availability", sa.Text(), nullable=False, server_default="pending_licence"),
        sa.UniqueConstraint("symbol", "market_id", name="uq_instruments_symbol_market_id"),
        sa.CheckConstraint(
            "asset_class IN ('equity','crypto','metal','fx','index','fund')",
            name="asset_class",
        ),
        sa.CheckConstraint(
            "availability IN ('enabled','pending_licence','disabled')",
            name="availability",
        ),
        sa.CheckConstraint(
            "price_precision IS NULL OR price_precision >= 0",
            name="price_precision_non_negative",
        ),
        sa.CheckConstraint(
            "tick_size IS NULL OR (tick_size > 0 "
            "AND tick_size <> 'NaN'::numeric "
            "AND tick_size <> 'Infinity'::numeric "
            "AND tick_size <> '-Infinity'::numeric)",
            name="tick_size_positive_finite",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_instruments_market_id", "instruments", ["market_id"], schema=SCHEMA)

    op.create_table(
        "data_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("default_origin", sa.Text(), nullable=False),
        sa.Column("licence_status", sa.Text(), nullable=False),
        sa.Column("requires_auth", sa.Boolean(), nullable=False),
        sa.Column("rate_limit_spec", postgresql.JSONB(), nullable=True),
        sa.CheckConstraint(
            "default_origin IN ('user_csv','synthetic','provider_api','licensed_vendor')",
            name="default_origin",
        ),
        sa.CheckConstraint(
            "licence_status IN ('internal_only','pending','cleared','not_required')",
            name="licence_status",
        ),
        schema=SCHEMA,
    )

    op.create_table(
        "data_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "provider_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.data_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "instrument_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.instruments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("provider_symbol", sa.String(64), nullable=False),
        sa.Column("source_timezone", sa.Text(), nullable=False),
        sa.Column("bar_label_convention", sa.Text(), nullable=False),
        sa.Column("bar_convention_status", sa.Text(), nullable=False),
        sa.UniqueConstraint(
            "provider_id",
            "instrument_id",
            "provider_symbol",
            name="uq_data_sources_provider_instrument_symbol",
        ),
        sa.CheckConstraint(
            "bar_label_convention IN ('open','close','unconfirmed')",
            name="bar_label_convention",
        ),
        sa.CheckConstraint(
            "bar_convention_status IN ('confirmed','unconfirmed')",
            name="bar_convention_status",
        ),
        sa.CheckConstraint(
            "(bar_label_convention = 'unconfirmed') = (bar_convention_status = 'unconfirmed')",
            name="convention_status_pairing",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_data_sources_provider_id", "data_sources", ["provider_id"], schema=SCHEMA)
    op.create_index("ix_data_sources_instrument_id", "data_sources", ["instrument_id"], schema=SCHEMA)

    op.create_table(
        "currency_pairs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("base_currency", sa.Text(), nullable=False),
        sa.Column("quote_currency", sa.Text(), nullable=False),
        sa.UniqueConstraint("base_currency", "quote_currency", name="uq_currency_pairs_base_quote"),
        sa.CheckConstraint("base_currency <> quote_currency", name="distinct_currencies"),
        schema=SCHEMA,
    )

    # 2. Immutable market-data tables
    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "parent_dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column(
            "instrument_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.instruments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "provider_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.data_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_dataset_id", sa.Text(), nullable=True),
        sa.Column("data_origin", sa.Text(), nullable=False),
        sa.Column("temporal_class", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("frequency", sa.Text(), nullable=False),
        sa.Column("adjustment_method", sa.Text(), nullable=False),
        sa.Column("quote_currency", sa.Text(), nullable=False),
        sa.Column("effective_source_timezone", sa.Text(), nullable=False),
        sa.Column("effective_calendar_id", sa.Text(), nullable=False),
        sa.Column("effective_bar_label_convention", sa.Text(), nullable=False),
        sa.Column("effective_bar_convention_status", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version_number >= 1", name="version_number_positive"),
        sa.CheckConstraint(
            "(parent_dataset_id IS NULL AND version_number = 1) "
            "OR (parent_dataset_id IS NOT NULL AND version_number > 1)",
            name="revision_version_consistency",
        ),
        sa.CheckConstraint(
            "data_origin IN ('user_csv','synthetic','provider_api','licensed_vendor')",
            name="data_origin",
        ),
        sa.CheckConstraint(
            "temporal_class IN ('historical','delayed','live','not_applicable')",
            name="temporal_class",
        ),
        sa.CheckConstraint(
            "(data_origin = 'synthetic' AND is_synthetic = TRUE AND temporal_class = 'not_applicable') "
            "OR (data_origin <> 'synthetic' AND is_synthetic = FALSE AND temporal_class <> 'not_applicable')",
            name="adr003_classification_invariants",
        ),
        sa.CheckConstraint(
            "frequency IN ('1m','5m','15m','1h','1d','1w','1mo')",
            name="frequency",
        ),
        sa.CheckConstraint(
            "adjustment_method IN ('raw','split_adjusted','total_return')",
            name="adjustment_method",
        ),
        sa.CheckConstraint(
            "effective_bar_label_convention IN ('open','close','unconfirmed')",
            name="effective_bar_label_convention",
        ),
        sa.CheckConstraint(
            "effective_bar_convention_status IN ('confirmed','unconfirmed')",
            name="effective_bar_convention_status",
        ),
        sa.CheckConstraint(
            "(effective_bar_label_convention = 'unconfirmed') = "
            "(effective_bar_convention_status = 'unconfirmed')",
            name="effective_convention_pairing",
        ),
        sa.CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name="content_hash_sha256"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_datasets_instrument_frequency_retrieved_at",
        "datasets",
        ["instrument_id", "frequency", sa.text("retrieved_at DESC")],
        schema=SCHEMA,
    )
    op.create_index("ix_datasets_content_hash", "datasets", ["content_hash"], schema=SCHEMA)
    op.create_index("ix_datasets_provider_id", "datasets", ["provider_id"], schema=SCHEMA)
    op.create_index(
        "ix_datasets_parent_dataset_id",
        "datasets",
        ["parent_dataset_id"],
        schema=SCHEMA,
        postgresql_where=sa.text("parent_dataset_id IS NOT NULL"),
    )

    op.create_table(
        "ohlcv_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("ts_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("session_date", sa.Date(), nullable=True),
        sa.Column("source_timestamp", sa.Text(), nullable=False),
        sa.Column("source_tz", sa.Text(), nullable=True),
        sa.Column("open", sa.Numeric(64, 18), nullable=False),
        sa.Column("high", sa.Numeric(64, 18), nullable=False),
        sa.Column("low", sa.Numeric(64, 18), nullable=False),
        sa.Column("close", sa.Numeric(64, 18), nullable=False),
        sa.Column("volume", sa.Numeric(64, 18), nullable=True),
        sa.Column("volume_status", sa.Text(), nullable=False),
        sa.Column("disposition", sa.Text(), nullable=False),
        sa.Column(
            "issue_codes",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "revision_of",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.ohlcv_observations.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.CheckConstraint("source_row_number >= 1", name="source_row_number_positive"),
        sa.CheckConstraint("length(source_timestamp) >= 1", name="source_timestamp_non_empty"),
        _pos_finite("open", "open_positive_finite"),
        _pos_finite("high", "high_positive_finite"),
        _pos_finite("low", "low_positive_finite"),
        _pos_finite("close", "close_positive_finite"),
        sa.CheckConstraint(
            "volume IS NULL OR (volume >= 0 "
            "AND volume <> 'NaN'::numeric "
            "AND volume <> 'Infinity'::numeric "
            "AND volume <> '-Infinity'::numeric)",
            name="volume_non_negative_finite",
        ),
        sa.CheckConstraint(
            "volume_status IN ('present','zero','declared_null','missing_upstream')",
            name="volume_status",
        ),
        sa.CheckConstraint(
            "(volume IS NULL AND volume_status IN ('declared_null','missing_upstream')) "
            "OR (volume = 0 AND volume_status = 'zero') "
            "OR (volume > 0 AND volume_status = 'present')",
            name="volume_status_consistency",
        ),
        sa.CheckConstraint(
            "disposition IN ('accepted','warning','quarantined','rejected')",
            name="disposition",
        ),
        schema=SCHEMA,
    )
    # Non-unique audit indexes (Safeguard A: duplicates remain persistable)
    op.create_index(
        "ix_ohlcv_observations_dataset_source_row",
        "ohlcv_observations",
        ["dataset_id", "source_row_number"],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_ohlcv_observations_dataset_session_date",
        "ohlcv_observations",
        ["dataset_id", "session_date"],
        schema=SCHEMA,
        postgresql_where=sa.text("session_date IS NOT NULL"),
    )
    # Partial unique indexes on eligible rows only (OD-2.6-05 + Safeguard C)
    op.create_index(
        "uq_ohlcv_observations_eligible_ts_utc",
        "ohlcv_observations",
        ["dataset_id", "ts_utc"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text("ts_utc IS NOT NULL AND disposition IN ('accepted','warning')"),
    )
    op.create_index(
        "uq_ohlcv_observations_eligible_null_ts_session_date",
        "ohlcv_observations",
        ["dataset_id", "session_date"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text(
            "ts_utc IS NULL AND session_date IS NOT NULL AND disposition IN ('accepted','warning')"
        ),
    )
    op.create_index(
        "ix_ohlcv_observations_revision_of",
        "ohlcv_observations",
        ["revision_of"],
        schema=SCHEMA,
        postgresql_where=sa.text("revision_of IS NOT NULL"),
    )

    op.create_table(
        "fx_rates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "currency_pair_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.currency_pairs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("ts_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_timestamp", sa.Text(), nullable=False),
        sa.Column("source_tz", sa.Text(), nullable=True),
        sa.Column("rate", sa.Numeric(64, 18), nullable=False),
        sa.Column("is_inverted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.UniqueConstraint(
            "dataset_id", "currency_pair_id", "ts_utc", name="uq_fx_rates_dataset_pair_ts_utc"
        ),
        sa.CheckConstraint("length(source_timestamp) >= 1", name="source_timestamp_non_empty"),
        _pos_finite("rate", "rate_positive_finite"),
        schema=SCHEMA,
    )
    op.create_index("ix_fx_rates_dataset_id", "fx_rates", ["dataset_id"], schema=SCHEMA)
    op.create_index("ix_fx_rates_currency_pair_id", "fx_rates", ["currency_pair_id"], schema=SCHEMA)

    # 3. Governance tables
    op.create_table(
        "data_import_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "provider_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.data_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False, server_default="pending"),
        sa.Column("file_name", sa.Text(), nullable=True),
        sa.Column("file_hash", sa.String(64), nullable=True),
        sa.Column("rows_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rows_accepted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rows_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending','running','completed','quarantined','failed')",
            name="status",
        ),
        sa.CheckConstraint(
            "file_hash IS NULL OR file_hash ~ '^[0-9a-f]{64}$'",
            name="file_hash_sha256",
        ),
        sa.CheckConstraint("rows_received >= 0", name="rows_received_non_negative"),
        sa.CheckConstraint("rows_accepted >= 0", name="rows_accepted_non_negative"),
        sa.CheckConstraint("rows_rejected >= 0", name="rows_rejected_non_negative"),
        sa.CheckConstraint("retry_count >= 0", name="retry_count_non_negative"),
        sa.CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="completed_after_created",
        ),
        sa.CheckConstraint(
            "started_at IS NULL OR started_at >= created_at",
            name="started_after_created",
        ),
        sa.CheckConstraint(
            "lease_expires_at IS NULL OR claimed_at IS NULL OR lease_expires_at >= claimed_at",
            name="lease_after_claimed",
        ),
        schema=SCHEMA,
    )
    op.create_index("ix_data_import_jobs_provider_id", "data_import_jobs", ["provider_id"], schema=SCHEMA)
    op.create_index(
        "uq_data_import_jobs_idempotency_key",
        "data_import_jobs",
        ["idempotency_key"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )
    op.create_index(
        "ix_data_import_jobs_status_created_at",
        "data_import_jobs",
        ["status", sa.text("created_at DESC")],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_data_import_jobs_lease_expires_at",
        "data_import_jobs",
        ["lease_expires_at"],
        schema=SCHEMA,
        postgresql_where=sa.text("status = 'running' AND lease_expires_at IS NOT NULL"),
    )
    op.create_index(
        "ix_data_import_jobs_dataset_id",
        "data_import_jobs",
        ["dataset_id"],
        schema=SCHEMA,
        postgresql_where=sa.text("dataset_id IS NOT NULL"),
    )

    op.create_table(
        "validation_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("validator_version", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("critical_count", sa.Integer(), nullable=False),
        sa.Column("high_count", sa.Integer(), nullable=False),
        sa.Column("medium_count", sa.Integer(), nullable=False),
        sa.Column("low_count", sa.Integer(), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(validator_version) >= 1", name="validator_version_non_empty"),
        sa.CheckConstraint("outcome IN ('valid','quarantined','rejected')", name="outcome"),
        sa.CheckConstraint("critical_count >= 0", name="critical_count_non_negative"),
        sa.CheckConstraint("high_count >= 0", name="high_count_non_negative"),
        sa.CheckConstraint("medium_count >= 0", name="medium_count_non_negative"),
        sa.CheckConstraint("low_count >= 0", name="low_count_non_negative"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_validation_results_dataset_checked_at_id",
        "validation_results",
        ["dataset_id", sa.text("checked_at DESC"), sa.text("id DESC")],
        schema=SCHEMA,
    )

    op.create_table(
        "validation_run_summaries",
        sa.Column(
            "validation_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.validation_results.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("normalization_version", sa.Text(), nullable=False),
        sa.Column("informational_count", sa.Integer(), nullable=False),
        sa.Column("issues_truncated", sa.Boolean(), nullable=False),
        sa.Column("total_issue_count", sa.Integer(), nullable=False),
        sa.Column("accepted_count", sa.Integer(), nullable=False),
        sa.Column("warning_count", sa.Integer(), nullable=False),
        sa.Column("quarantined_count", sa.Integer(), nullable=False),
        sa.Column("rejected_count", sa.Integer(), nullable=False),
        sa.Column("effective_bar_convention_status", sa.Text(), nullable=False),
        sa.CheckConstraint("informational_count >= 0", name="informational_count_non_negative"),
        sa.CheckConstraint("total_issue_count >= 0", name="total_issue_count_non_negative"),
        sa.CheckConstraint("accepted_count >= 0", name="accepted_count_non_negative"),
        sa.CheckConstraint("warning_count >= 0", name="warning_count_non_negative"),
        sa.CheckConstraint("quarantined_count >= 0", name="quarantined_count_non_negative"),
        sa.CheckConstraint("rejected_count >= 0", name="rejected_count_non_negative"),
        sa.CheckConstraint(
            "effective_bar_convention_status IN ('confirmed','unconfirmed')",
            name="effective_bar_convention_status",
        ),
        sa.CheckConstraint(
            "length(normalization_version) >= 1",
            name="normalization_version_non_empty",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_validation_run_summaries_dataset_id",
        "validation_run_summaries",
        ["dataset_id"],
        schema=SCHEMA,
    )

    op.create_table(
        "data_quality_issues",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "validation_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.validation_results.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column("rule_code", sa.Text(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=True),
        sa.Column("field_name", sa.Text(), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "severity IN ('CRITICAL','HIGH','MEDIUM','LOW','INFORMATIONAL')",
            name="severity",
        ),
        sa.CheckConstraint("length(rule_code) >= 1", name="rule_code_non_empty"),
        sa.CheckConstraint("row_number IS NULL OR row_number >= 1", name="row_number_positive"),
        sa.CheckConstraint("length(message) >= 1", name="message_non_empty"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_data_quality_issues_validation_result_severity_row",
        "data_quality_issues",
        ["validation_result_id", "severity", "row_number"],
        schema=SCHEMA,
    )

    op.create_table(
        "provenance_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.datasets.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column("data_origin", sa.Text(), nullable=False),
        sa.Column("temporal_class", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column(
            "provider_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(f"{SCHEMA}.data_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("licence_id", sa.Text(), nullable=True),
        sa.Column("rights_attested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rights_attestation_scope", sa.Text(), nullable=True),
        sa.Column("rights_attestation_actor", sa.Text(), nullable=True),
        sa.Column("rights_attestation_note", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "data_origin IN ('user_csv','synthetic','provider_api','licensed_vendor')",
            name="data_origin",
        ),
        sa.CheckConstraint(
            "temporal_class IN ('historical','delayed','live','not_applicable')",
            name="temporal_class",
        ),
        sa.CheckConstraint(
            "(data_origin = 'synthetic' AND is_synthetic = TRUE AND temporal_class = 'not_applicable') "
            "OR (data_origin <> 'synthetic' AND is_synthetic = FALSE AND temporal_class <> 'not_applicable')",
            name="adr003_classification_invariants",
        ),
        sa.CheckConstraint("length(source_reference) >= 1", name="source_reference_non_empty"),
        sa.CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name="content_hash_sha256"),
        schema=SCHEMA,
    )
    op.create_index("ix_provenance_records_provider_id", "provenance_records", ["provider_id"], schema=SCHEMA)


def downgrade() -> None:
    # Safe ONLY on empty/disposable databases (OD-2.6-10).
    for table in (
        "provenance_records",
        "data_quality_issues",
        "validation_run_summaries",
        "validation_results",
        "data_import_jobs",
        "fx_rates",
        "ohlcv_observations",
        "datasets",
        "currency_pairs",
        "data_sources",
        "data_providers",
        "instruments",
        "markets",
        "exchanges",
    ):
        op.drop_table(table, schema=SCHEMA)
