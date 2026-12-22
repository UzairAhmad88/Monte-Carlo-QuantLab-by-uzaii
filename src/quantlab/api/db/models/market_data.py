"""Immutable market-data ORM models: Dataset, OhlcvObservation, FxRate."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from quantlab.api.db.base import QUANTLAB_SCHEMA, Base


def _finite_pos_check(col: str, name: str) -> CheckConstraint:
    return CheckConstraint(
        f"{col} > 0 AND {col} <> 'NaN'::numeric "
        f"AND {col} <> 'Infinity'::numeric AND {col} <> '-Infinity'::numeric",
        name=name,
    )


class DatasetModel(Base):
    """Immutable provenance-tracked dataset version (ADR-018)."""

    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint(
            "(parent_dataset_id IS NULL AND version_number = 1) "
            "OR (parent_dataset_id IS NOT NULL AND version_number > 1)",
            name="revision_version_consistency",
        ),
        CheckConstraint(
            "data_origin IN ('user_csv','synthetic','provider_api','licensed_vendor')",
            name="data_origin",
        ),
        CheckConstraint(
            "temporal_class IN ('historical','delayed','live','not_applicable')",
            name="temporal_class",
        ),
        CheckConstraint(
            "(data_origin = 'synthetic' AND is_synthetic = TRUE AND temporal_class = 'not_applicable') "
            "OR (data_origin <> 'synthetic' AND is_synthetic = FALSE AND temporal_class <> 'not_applicable')",
            name="adr003_classification_invariants",
        ),
        CheckConstraint(
            "frequency IN ('1m','5m','15m','1h','1d','1w','1mo')",
            name="frequency",
        ),
        CheckConstraint(
            "adjustment_method IN ('raw','split_adjusted','total_return')",
            name="adjustment_method",
        ),
        CheckConstraint(
            "effective_bar_label_convention IN ('open','close','unconfirmed')",
            name="effective_bar_label_convention",
        ),
        CheckConstraint(
            "effective_bar_convention_status IN ('confirmed','unconfirmed')",
            name="effective_bar_convention_status",
        ),
        CheckConstraint(
            "(effective_bar_label_convention = 'unconfirmed') = "
            "(effective_bar_convention_status = 'unconfirmed')",
            name="effective_convention_pairing",
        ),
        CheckConstraint(
            "content_hash ~ '^[0-9a-f]{64}$'",
            name="content_hash_sha256",
        ),
        Index(
            "ix_datasets_instrument_frequency_retrieved_at",
            "instrument_id",
            "frequency",
            text("retrieved_at DESC"),
        ),
        Index("ix_datasets_content_hash", "content_hash"),
        Index(
            "ix_datasets_parent_dataset_id",
            "parent_dataset_id",
            postgresql_where=text("parent_dataset_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    parent_dataset_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    instrument_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.instruments.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.data_providers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_dataset_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_origin: Mapped[str] = mapped_column(Text, nullable=False)
    temporal_class: Mapped[str] = mapped_column(Text, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    frequency: Mapped[str] = mapped_column(Text, nullable=False)
    adjustment_method: Mapped[str] = mapped_column(Text, nullable=False)
    quote_currency: Mapped[str] = mapped_column(Text, nullable=False)
    effective_source_timezone: Mapped[str] = mapped_column(Text, nullable=False)
    effective_calendar_id: Mapped[str] = mapped_column(Text, nullable=False)
    effective_bar_label_convention: Mapped[str] = mapped_column(Text, nullable=False)
    effective_bar_convention_status: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OhlcvObservationModel(Base):
    """Immutable canonical OHLCV observation row (ADR-018, OD-2.6-04, OD-2.6-05).

    Intentionally allows duplicate ``source_row_number`` and duplicate ``ts_utc``
    / ``session_date`` when ``disposition`` is ``'quarantined'`` or ``'rejected'``
    so invalid source observations remain auditable in PostgreSQL.
    """

    __tablename__ = "ohlcv_observations"
    __table_args__ = (
        CheckConstraint("source_row_number >= 1", name="source_row_number_positive"),
        CheckConstraint("length(source_timestamp) >= 1", name="source_timestamp_non_empty"),
        _finite_pos_check("open", "open_positive_finite"),
        _finite_pos_check("high", "high_positive_finite"),
        _finite_pos_check("low", "low_positive_finite"),
        _finite_pos_check("close", "close_positive_finite"),
        CheckConstraint(
            "volume IS NULL OR (volume >= 0 "
            "AND volume <> 'NaN'::numeric "
            "AND volume <> 'Infinity'::numeric "
            "AND volume <> '-Infinity'::numeric)",
            name="volume_non_negative_finite",
        ),
        CheckConstraint(
            "volume_status IN ('present','zero','declared_null','missing_upstream')",
            name="volume_status",
        ),
        CheckConstraint(
            "(volume IS NULL AND volume_status IN ('declared_null','missing_upstream')) "
            "OR (volume = 0 AND volume_status = 'zero') "
            "OR (volume > 0 AND volume_status = 'present')",
            name="volume_status_consistency",
        ),
        CheckConstraint(
            "disposition IN ('accepted','warning','quarantined','rejected')",
            name="disposition",
        ),
        # Non-unique audit index on source_row_number (duplicates remain persistable!)
        Index(
            "ix_ohlcv_observations_dataset_source_row",
            "dataset_id",
            "source_row_number",
        ),
        # Non-unique audit index on session_date
        Index(
            "ix_ohlcv_observations_dataset_session_date",
            "dataset_id",
            "session_date",
            postgresql_where=text("session_date IS NOT NULL"),
        ),
        # Partial UNIQUE on eligible timestamped rows only
        Index(
            "uq_ohlcv_observations_eligible_ts_utc",
            "dataset_id",
            "ts_utc",
            unique=True,
            postgresql_where=text(
                "ts_utc IS NOT NULL AND disposition IN ('accepted','warning')"
            ),
        ),
        # Partial UNIQUE on eligible date-only daily rows (ts_utc IS NULL)
        Index(
            "uq_ohlcv_observations_eligible_null_ts_session_date",
            "dataset_id",
            "session_date",
            unique=True,
            postgresql_where=text(
                "ts_utc IS NULL AND session_date IS NOT NULL AND disposition IN ('accepted','warning')"
            ),
        ),
        Index(
            "ix_ohlcv_observations_revision_of",
            "revision_of",
            postgresql_where=text("revision_of IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ts_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    session_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_timestamp: Mapped[str] = mapped_column(Text, nullable=False)
    source_tz: Mapped[str | None] = mapped_column(Text, nullable=True)
    open: Mapped[Decimal] = mapped_column(Numeric(64, 18), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(64, 18), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(64, 18), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(64, 18), nullable=False)
    volume: Mapped[Decimal | None] = mapped_column(Numeric(64, 18), nullable=True)
    volume_status: Mapped[str] = mapped_column(Text, nullable=False)
    disposition: Mapped[str] = mapped_column(Text, nullable=False)
    issue_codes: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    revision_of: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.ohlcv_observations.id", ondelete="RESTRICT"),
        nullable=True,
    )


class FxRateModel(Base):
    """Immutable provenance-tagged FX rate observation (``rate = quote / base``).

    Preserves audit fields (``source_row_number``, ``session_date``,
    ``disposition``, ``issue_codes``) and allows duplicate/unresolved rows when
    quarantined or rejected, matching ``OhlcvObservationModel`` (ADR-018).
    """

    __tablename__ = "fx_rates"
    __table_args__ = (
        CheckConstraint("source_row_number >= 1", name="source_row_number_positive"),
        CheckConstraint("length(source_timestamp) >= 1", name="source_timestamp_non_empty"),
        _finite_pos_check("rate", "rate_positive_finite"),
        CheckConstraint(
            "disposition IN ('accepted','warning','quarantined','rejected')",
            name="disposition",
        ),
        Index("ix_fx_rates_dataset_source_row", "dataset_id", "source_row_number"),
        Index(
            "ix_fx_rates_dataset_session_date",
            "dataset_id",
            "session_date",
            postgresql_where=text("session_date IS NOT NULL"),
        ),
        Index(
            "uq_fx_rates_eligible_ts_utc",
            "dataset_id",
            "currency_pair_id",
            "ts_utc",
            unique=True,
            postgresql_where=text("ts_utc IS NOT NULL AND disposition IN ('accepted','warning')"),
        ),
        Index(
            "uq_fx_rates_eligible_null_ts_session_date",
            "dataset_id",
            "currency_pair_id",
            "session_date",
            unique=True,
            postgresql_where=text(
                "ts_utc IS NULL AND session_date IS NOT NULL AND disposition IN ('accepted','warning')"
            ),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    currency_pair_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.currency_pairs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_row_number: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    ts_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    session_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_timestamp: Mapped[str] = mapped_column(Text, nullable=False)
    source_tz: Mapped[str | None] = mapped_column(Text, nullable=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(64, 18), nullable=False)
    is_inverted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    disposition: Mapped[str] = mapped_column(Text, nullable=False, server_default="accepted")
    issue_codes: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
