"""Governance ORM models: DataImportJob, ValidationResult, ValidationRunSummary, DataQualityIssue, ProvenanceRecord."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from quantlab.api.db.base import QUANTLAB_SCHEMA, Base


class DataImportJobModel(Base):
    """Controlled-mutable ingestion job with crash-recovery lease fields (ADR-018)."""

    __tablename__ = "data_import_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','running','completed','quarantined','failed')",
            name="status",
        ),
        CheckConstraint(
            "file_hash IS NULL OR file_hash ~ '^[0-9a-f]{64}$'",
            name="file_hash_sha256",
        ),
        CheckConstraint("rows_received >= 0", name="rows_received_non_negative"),
        CheckConstraint("rows_accepted >= 0", name="rows_accepted_non_negative"),
        CheckConstraint("rows_rejected >= 0", name="rows_rejected_non_negative"),
        CheckConstraint("retry_count >= 0", name="retry_count_non_negative"),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="completed_after_created",
        ),
        CheckConstraint(
            "started_at IS NULL OR started_at >= created_at",
            name="started_after_created",
        ),
        CheckConstraint(
            "lease_expires_at IS NULL OR claimed_at IS NULL OR lease_expires_at >= claimed_at",
            name="lease_after_claimed",
        ),
        Index(
            "uq_data_import_jobs_idempotency_key",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
        Index(
            "ix_data_import_jobs_status_created_at",
            "status",
            text("created_at DESC"),
        ),
        Index(
            "ix_data_import_jobs_lease_expires_at",
            "lease_expires_at",
            postgresql_where=text("status = 'running' AND lease_expires_at IS NOT NULL"),
        ),
        Index(
            "ix_data_import_jobs_dataset_id",
            "dataset_id",
            postgresql_where=text("dataset_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=True,
    )
    provider_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.data_providers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    file_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rows_received: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rows_accepted: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rows_rejected: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    idempotency_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Crash-recovery & failure metadata (Safeguard B)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ValidationResultModel(Base):
    """Append-only validation summary outcome (ADR-018)."""

    __tablename__ = "validation_results"
    __table_args__ = (
        CheckConstraint("length(validator_version) >= 1", name="validator_version_non_empty"),
        CheckConstraint("outcome IN ('valid','quarantined','rejected')", name="outcome"),
        CheckConstraint("critical_count >= 0", name="critical_count_non_negative"),
        CheckConstraint("high_count >= 0", name="high_count_non_negative"),
        CheckConstraint("medium_count >= 0", name="medium_count_non_negative"),
        CheckConstraint("low_count >= 0", name="low_count_non_negative"),
        Index(
            "ix_validation_results_dataset_checked_at_id",
            "dataset_id",
            text("checked_at DESC"),
            text("id DESC"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    validator_version: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    critical_count: Mapped[int] = mapped_column(Integer, nullable=False)
    high_count: Mapped[int] = mapped_column(Integer, nullable=False)
    medium_count: Mapped[int] = mapped_column(Integer, nullable=False)
    low_count: Mapped[int] = mapped_column(Integer, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ValidationRunSummaryModel(Base):
    """Append-only companion table preserving full Step 2.5 report metadata (OD-2.6-07)."""

    __tablename__ = "validation_run_summaries"
    __table_args__ = (
        CheckConstraint("informational_count >= 0", name="informational_count_non_negative"),
        CheckConstraint("total_issue_count >= 0", name="total_issue_count_non_negative"),
        CheckConstraint("accepted_count >= 0", name="accepted_count_non_negative"),
        CheckConstraint("warning_count >= 0", name="warning_count_non_negative"),
        CheckConstraint("quarantined_count >= 0", name="quarantined_count_non_negative"),
        CheckConstraint("rejected_count >= 0", name="rejected_count_non_negative"),
        CheckConstraint(
            "effective_bar_convention_status IN ('confirmed','unconfirmed')",
            name="effective_bar_convention_status",
        ),
        CheckConstraint(
            "length(normalization_version) >= 1",
            name="normalization_version_non_empty",
        ),
        Index(
            "ix_validation_run_summaries_dataset_id",
            "dataset_id",
        ),
    )

    validation_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.validation_results.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    dataset_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    normalization_version: Mapped[str] = mapped_column(Text, nullable=False)
    informational_count: Mapped[int] = mapped_column(Integer, nullable=False)
    issues_truncated: Mapped[bool] = mapped_column(Boolean, nullable=False)
    total_issue_count: Mapped[int] = mapped_column(Integer, nullable=False)
    accepted_count: Mapped[int] = mapped_column(Integer, nullable=False)
    warning_count: Mapped[int] = mapped_column(Integer, nullable=False)
    quarantined_count: Mapped[int] = mapped_column(Integer, nullable=False)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_bar_convention_status: Mapped[str] = mapped_column(Text, nullable=False)


class DataQualityIssueModel(Base):
    """Immutable individual validation finding tied to a ``ValidationResult`` (ADR-018)."""

    __tablename__ = "data_quality_issues"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('CRITICAL','HIGH','MEDIUM','LOW','INFORMATIONAL')",
            name="severity",
        ),
        CheckConstraint("length(rule_code) >= 1", name="rule_code_non_empty"),
        CheckConstraint("row_number IS NULL OR row_number >= 1", name="row_number_positive"),
        CheckConstraint("length(message) >= 1", name="message_non_empty"),
        Index(
            "ix_data_quality_issues_validation_result_severity_row",
            "validation_result_id",
            "severity",
            "row_number",
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    validation_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.validation_results.id", ondelete="RESTRICT"),
        nullable=False,
    )
    severity: Mapped[str] = mapped_column(Text, nullable=False)
    rule_code: Mapped[str] = mapped_column(Text, nullable=False)
    row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    field_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_value: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProvenanceRecordModel(Base):
    """Immutable lineage & rights-attestation record (ADR-008 / ADR-018)."""

    __tablename__ = "provenance_records"
    __table_args__ = (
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
        CheckConstraint("length(source_reference) >= 1", name="source_reference_non_empty"),
        CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name="content_hash_sha256"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.datasets.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    data_origin: Mapped[str] = mapped_column(Text, nullable=False)
    temporal_class: Mapped[str] = mapped_column(Text, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    provider_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.data_providers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_reference: Mapped[str] = mapped_column(Text, nullable=False)
    licence_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    rights_attested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rights_attestation_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    rights_attestation_actor: Mapped[str | None] = mapped_column(Text, nullable=True)
    rights_attestation_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
