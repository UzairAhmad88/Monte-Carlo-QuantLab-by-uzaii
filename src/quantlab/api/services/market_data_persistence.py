"""Three-transaction market-data persistence & stale-job recovery service (Step 2.6).

Transaction ownership lives strictly here (never inside repositories):
- **Tx 1:** Validate idempotency key & insert ``pending`` ``DataImportJob``.
- **Off-DB:** Caller runs Stage 1-4 acquisition/normalization/validation with no DB lock.
- **Tx 2:** Atomically claim job, insert ``Dataset``, ``ProvenanceRecord``,
  chunked ``OhlcvObservation`` rows, ``ValidationResult``, ``ValidationRunSummary``,
  ``DataQualityIssue`` rows, and finalize ``DataImportJob`` (write-once ``dataset_id``).
- **Tx 3:** On Tx 2 rollback, open a fresh session and record ``failed`` metadata.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from quantlab.api.db.mappers import (
    dataset_to_orm,
    provenance_to_orm,
    validation_result_to_orm,
)
from quantlab.api.db.models import (
    DataImportJobModel,
    ValidationRunSummaryModel,
)
from quantlab.api.db.repositories import (
    DatasetRepository,
    ImportJobRepository,
    ObservationRepository,
    ValidationRepository,
)
from quantlab.api.db.repositories.import_job_repo import DEFAULT_LEASE_SECONDS
from quantlab.api.db.repositories.observation_repo import DEFAULT_BATCH_SIZE
from quantlab.market_data.normalization.service import NormalizationAndValidationReport
from quantlab.schemas import (
    Dataset,
    ImportJobStatus,
    ProvenanceRecord,
    ValidationOutcome,
)

# PostgreSQL transient SQLSTATEs safe for bounded retry of atomic Tx 2
TRANSIENT_PG_SQLSTATES = frozenset({"40P01", "40001"})
DEFAULT_MAX_TX_RETRIES = 3
DEFAULT_MAX_JOB_RETRIES = 3


class ImportJobConflictError(RuntimeError):
    """Raised when an import job cannot be claimed or conflicts with an existing key."""


class PersistenceWorkflowError(RuntimeError):
    """Raised when atomic persistence fails and has been recorded as failed in Tx 3."""


@dataclass(frozen=True)
class ImportRegistrationResult:
    job_id: UUID
    already_existed: bool
    status: ImportJobStatus
    dataset_id: UUID | None


@dataclass(frozen=True)
class PersistDatasetResult:
    job_id: UUID
    dataset_id: UUID
    validation_result_id: UUID
    terminal_status: ImportJobStatus
    observations_persisted: int
    issues_persisted: int


@dataclass(frozen=True)
class StaleJobRecoveryResult:
    checked: int
    failed_exceeded_retries: int
    eligible_for_reclaim: tuple[UUID, ...]


def _is_transient_pg_error(exc: DBAPIError) -> bool:
    orig = exc.orig
    if orig is None:
        return False
    sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    return sqlstate in TRANSIENT_PG_SQLSTATES


def _terminal_status_for_outcome(outcome: ValidationOutcome) -> ImportJobStatus:
    if outcome == ValidationOutcome.VALID:
        return ImportJobStatus.COMPLETED
    if outcome == ValidationOutcome.QUARANTINED:
        return ImportJobStatus.QUARANTINED
    return ImportJobStatus.FAILED


def _sanitize_error_message(exc: BaseException) -> str:
    msg = f"{type(exc).__name__}: {exc}"
    return msg[:512]


class MarketDataPersistenceService:
    """Orchestrates OD-2.6-08 three-transaction persistence & Safeguard B recovery."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        clock: Callable[[], datetime] | None = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
        max_tx_retries: int = DEFAULT_MAX_TX_RETRIES,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock or (lambda: datetime.now(UTC))
        self._batch_size = batch_size
        self._lease_seconds = lease_seconds
        self._max_tx_retries = max_tx_retries

    # --- Transaction 1: Import registration ---

    def register_import_job(
        self,
        *,
        provider_id: UUID,
        file_name: str | None = None,
        file_hash: str | None = None,
        idempotency_key: str | None = None,
        job_id: UUID | None = None,
    ) -> ImportRegistrationResult:
        """Tx 1: Create a ``pending`` job or return the existing one for ``idempotency_key``."""
        now = self._clock()
        new_id = job_id if job_id is not None else uuid4()
        try:
            with self._session_factory() as session, session.begin():
                job_repo = ImportJobRepository(session)
                if idempotency_key is not None:
                    existing = job_repo.get_by_idempotency_key(idempotency_key)
                    if existing is not None:
                        return ImportRegistrationResult(
                            job_id=existing.id,
                            already_existed=True,
                            status=ImportJobStatus(existing.status),
                            dataset_id=existing.dataset_id,
                        )
                job = DataImportJobModel(
                    id=new_id,
                    dataset_id=None,
                    provider_id=provider_id,
                    status=ImportJobStatus.PENDING.value,
                    file_name=file_name,
                    file_hash=file_hash,
                    rows_received=0,
                    rows_accepted=0,
                    rows_rejected=0,
                    idempotency_key=idempotency_key,
                    created_at=now,
                )
                job_repo.add(job)
            return ImportRegistrationResult(
                job_id=new_id,
                already_existed=False,
                status=ImportJobStatus.PENDING,
                dataset_id=None,
            )
        except IntegrityError:
            # Concurrent duplicate idempotency_key submission: look up winner cleanly.
            if idempotency_key is not None:
                with self._session_factory() as session:
                    existing = ImportJobRepository(session).get_by_idempotency_key(
                        idempotency_key
                    )
                    if existing is not None:
                        return ImportRegistrationResult(
                            job_id=existing.id,
                            already_existed=True,
                            status=ImportJobStatus(existing.status),
                            dataset_id=existing.dataset_id,
                        )
            raise

    # --- Transaction 2 (atomic) + Transaction 3 (failure recording) ---

    def persist_validated_dataset(
        self,
        *,
        job_id: UUID,
        dataset: Dataset,
        provenance: ProvenanceRecord,
        report: NormalizationAndValidationReport,
    ) -> PersistDatasetResult:
        """Tx 2: Atomically claim job and persist full Step 2.5 validation output."""
        if dataset.id != provenance.dataset_id or dataset.id != report.dataset_id:
            raise ValueError("dataset.id, provenance.dataset_id, and report.dataset_id must match.")

        terminal_status = _terminal_status_for_outcome(report.validation_result.outcome)
        obs_rows = [
            {
                "id": rec.observation.id,
                "dataset_id": dataset.id,
                "source_row_number": rec.source_row_number,
                "ts_utc": rec.observation.ts_utc,
                "session_date": rec.observation.session_date,
                "source_timestamp": rec.source_timestamp,
                "source_tz": rec.observation.source_tz,
                "open": rec.observation.open,
                "high": rec.observation.high,
                "low": rec.observation.low,
                "close": rec.observation.close,
                "volume": rec.observation.volume,
                "volume_status": rec.observation.volume_status.value,
                "disposition": rec.disposition,
                "issue_codes": list(rec.issue_codes),
                "revision_of": rec.observation.revision_of,
            }
            for rec in report.observations
            if rec.observation is not None
        ]
        issue_rows = [
            {
                "id": issue.id,
                "validation_result_id": issue.validation_result_id,
                "severity": issue.severity.value,
                "rule_code": issue.rule_code,
                "row_number": issue.row_number,
                "field_name": issue.field_name,
                "message": issue.message,
                "raw_value": issue.raw_value,
            }
            for issue in report.issues
        ]
        informational_count = max(
            0,
            report.total_issue_count
            - (
                report.validation_result.critical_count
                + report.validation_result.high_count
                + report.validation_result.medium_count
                + report.validation_result.low_count
            ),
        )

        last_exc: Exception | None = None
        for attempt in range(1, self._max_tx_retries + 1):
            now = self._clock()
            try:
                with self._session_factory() as session, session.begin():
                        job_repo = ImportJobRepository(session)
                        if not job_repo.try_claim(
                            job_id,
                            now_utc=now,
                            lease_seconds=self._lease_seconds,
                        ):
                            raise ImportJobConflictError(
                                f"Import job {job_id} could not be claimed (missing, active lease, or terminal)."
                            )

                        ds_repo = DatasetRepository(session)
                        ds_repo.add_dataset(dataset_to_orm(dataset))
                        # Flush parent Dataset before dependent ProvenanceRecord /
                        # OhlcvObservation / ValidationResult inserts (models have no
                        # ORM relationship() edges for unit-of-work ordering).
                        session.flush()
                        ds_repo.add_provenance(provenance_to_orm(provenance))

                        obs_repo = ObservationRepository(session)
                        obs_count = obs_repo.bulk_insert(obs_rows, batch_size=self._batch_size)

                        val_repo = ValidationRepository(session)
                        val_repo.add_result(validation_result_to_orm(report.validation_result))
                        # Flush parent ValidationResult before companion summary & issues.
                        session.flush()
                        val_repo.add_summary(
                            ValidationRunSummaryModel(
                                validation_result_id=report.validation_result.id,
                                dataset_id=dataset.id,
                                normalization_version=report.normalization_version,
                                informational_count=informational_count,
                                issues_truncated=report.issues_truncated,
                                total_issue_count=report.total_issue_count,
                                accepted_count=report.accepted_count,
                                warning_count=report.warning_count,
                                quarantined_count=report.quarantined_count,
                                rejected_count=report.rejected_count,
                                effective_bar_convention_status=(
                                    report.effective_bar_convention_status.value
                                ),
                            )
                        )
                        issue_count = val_repo.bulk_insert_issues(
                            issue_rows, batch_size=self._batch_size
                        )

                        linked = job_repo.finalize_with_dataset(
                            job_id,
                            dataset_id=dataset.id,
                            terminal_status=terminal_status,
                            rows_received=len(report.observations),
                            rows_accepted=report.accepted_count + report.warning_count,
                            rows_rejected=report.rejected_count,
                            completed_at=now,
                        )
                        if not linked:
                            raise ImportJobConflictError(
                                f"Import job {job_id} failed write-once dataset link."
                            )

                return PersistDatasetResult(
                    job_id=job_id,
                    dataset_id=dataset.id,
                    validation_result_id=report.validation_result.id,
                    terminal_status=terminal_status,
                    observations_persisted=obs_count,
                    issues_persisted=issue_count,
                )
            except ImportJobConflictError:
                raise
            except DBAPIError as exc:
                last_exc = exc
                if _is_transient_pg_error(exc) and attempt < self._max_tx_retries:
                    time.sleep(0.05 * (2 ** (attempt - 1)))
                    continue
                self._record_failure_tx3(
                    job_id=job_id,
                    error_code="PERSISTENCE_DB_ERROR",
                    error_message=_sanitize_error_message(exc),
                )
                raise PersistenceWorkflowError(
                    f"Atomic persistence failed for job {job_id}; rolled back and recorded failure."
                ) from exc
            except Exception as exc:
                last_exc = exc
                self._record_failure_tx3(
                    job_id=job_id,
                    error_code="PERSISTENCE_ERROR",
                    error_message=_sanitize_error_message(exc),
                )
                raise PersistenceWorkflowError(
                    f"Atomic persistence failed for job {job_id}; rolled back and recorded failure."
                ) from exc

        raise PersistenceWorkflowError(
            f"Atomic persistence exhausted retries for job {job_id}."
        ) from last_exc

    # --- Transaction 3: Best-effort failure recording ---

    def _record_failure_tx3(
        self,
        *,
        job_id: UUID,
        error_code: str,
        error_message: str,
    ) -> None:
        try:
            with self._session_factory() as session, session.begin():
                ImportJobRepository(session).mark_failed(
                    job_id,
                    error_code=error_code,
                    error_message=error_message,
                    completed_at=self._clock(),
                )
        except (SQLAlchemyError, OSError):
            # Best-effort audit record; stale-job recovery handles connection loss.
            return

    # --- Append-only revalidation ---

    def append_validation_report(
        self,
        *,
        dataset_id: UUID,
        report: NormalizationAndValidationReport,
    ) -> UUID:
        """Append a new ``ValidationResult`` + ``ValidationRunSummary`` + issues without rewriting history."""
        if dataset_id != report.dataset_id:
            raise ValueError("dataset_id must match report.dataset_id.")
        informational_count = max(
            0,
            report.total_issue_count
            - (
                report.validation_result.critical_count
                + report.validation_result.high_count
                + report.validation_result.medium_count
                + report.validation_result.low_count
            ),
        )
        issue_rows = [
            {
                "id": issue.id,
                "validation_result_id": issue.validation_result_id,
                "severity": issue.severity.value,
                "rule_code": issue.rule_code,
                "row_number": issue.row_number,
                "field_name": issue.field_name,
                "message": issue.message,
                "raw_value": issue.raw_value,
            }
            for issue in report.issues
        ]
        with self._session_factory() as session, session.begin():
            val_repo = ValidationRepository(session)
            val_repo.add_result(validation_result_to_orm(report.validation_result))
            # Flush parent ValidationResult before companion summary & issues.
            session.flush()
            val_repo.add_summary(
                ValidationRunSummaryModel(
                    validation_result_id=report.validation_result.id,
                    dataset_id=dataset_id,
                    normalization_version=report.normalization_version,
                    informational_count=informational_count,
                    issues_truncated=report.issues_truncated,
                    total_issue_count=report.total_issue_count,
                    accepted_count=report.accepted_count,
                    warning_count=report.warning_count,
                    quarantined_count=report.quarantined_count,
                    rejected_count=report.rejected_count,
                    effective_bar_convention_status=(
                        report.effective_bar_convention_status.value
                    ),
                )
            )
            val_repo.bulk_insert_issues(issue_rows, batch_size=self._batch_size)
        return report.validation_result.id

    # --- Safeguard B: Stale-job crash recovery interface (no background scheduler) ---

    def recover_stale_import_jobs(
        self,
        *,
        max_retries: int = DEFAULT_MAX_JOB_RETRIES,
        limit: int = 100,
    ) -> StaleJobRecoveryResult:
        """Inspect expired ``running`` leases; fail jobs exceeding ``max_retries``."""
        now = self._clock()
        failed_count = 0
        reclaimable: list[UUID] = []
        with self._session_factory() as session, session.begin():
            job_repo = ImportJobRepository(session)
            stale_jobs = job_repo.list_stale_running(now_utc=now, limit=limit)
            for job in stale_jobs:
                if job.retry_count >= max_retries:
                    if job_repo.mark_failed(
                        job.id,
                        error_code="LEASE_EXPIRED_MAX_RETRIES",
                        error_message=(
                            f"Import job lease expired after {job.retry_count} attempts."
                        ),
                        completed_at=now,
                    ):
                        failed_count += 1
                else:
                    reclaimable.append(job.id)
        return StaleJobRecoveryResult(
            checked=len(stale_jobs),
            failed_exceeded_retries=failed_count,
            eligible_for_reclaim=tuple(reclaimable),
        )
