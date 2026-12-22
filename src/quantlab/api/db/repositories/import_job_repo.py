"""Controlled DataImportJob repository with conditional claim & lease recovery (no hidden commits)."""

from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from quantlab.api.db.models import DataImportJobModel
from quantlab.schemas.enums import ImportJobStatus

DEFAULT_LEASE_SECONDS = 300


class ImportJobRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, model: DataImportJobModel) -> None:
        self._session.add(model)

    def get_by_id(self, job_id: UUID) -> DataImportJobModel | None:
        return self._session.get(DataImportJobModel, job_id)

    def get_by_idempotency_key(self, idempotency_key: str) -> DataImportJobModel | None:
        return self._session.scalar(
            select(DataImportJobModel).where(
                DataImportJobModel.idempotency_key == idempotency_key
            )
        )

    def try_claim(
        self,
        job_id: UUID,
        *,
        now_utc: datetime,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
    ) -> bool:
        """Atomically claim a ``pending`` job or reclaim an expired ``running`` lease."""
        lease_until = now_utc + timedelta(seconds=lease_seconds)
        stmt = (
            update(DataImportJobModel)
            .where(
                DataImportJobModel.id == job_id,
                or_(
                    DataImportJobModel.status == ImportJobStatus.PENDING.value,
                    and_(
                        DataImportJobModel.status == ImportJobStatus.RUNNING.value,
                        DataImportJobModel.lease_expires_at.is_not(None),
                        DataImportJobModel.lease_expires_at < now_utc,
                    ),
                ),
            )
            .values(
                status=ImportJobStatus.RUNNING.value,
                started_at=now_utc,
                claimed_at=now_utc,
                lease_expires_at=lease_until,
                last_attempt_at=now_utc,
                retry_count=DataImportJobModel.retry_count + 1,
            )
        )
        result = self._session.execute(stmt)
        return result.rowcount == 1  # type: ignore[union-attr]

    def finalize_with_dataset(
        self,
        job_id: UUID,
        *,
        dataset_id: UUID,
        terminal_status: ImportJobStatus,
        rows_received: int,
        rows_accepted: int,
        rows_rejected: int,
        completed_at: datetime,
    ) -> bool:
        """Write-once link ``dataset_id`` and transition ``running -> terminal_status``."""
        if terminal_status not in (
            ImportJobStatus.COMPLETED,
            ImportJobStatus.QUARANTINED,
            ImportJobStatus.FAILED,
        ):
            raise ValueError(f"Expected terminal status, got {terminal_status.value!r}.")
        stmt = (
            update(DataImportJobModel)
            .where(
                DataImportJobModel.id == job_id,
                DataImportJobModel.status == ImportJobStatus.RUNNING.value,
                DataImportJobModel.dataset_id.is_(None),
            )
            .values(
                dataset_id=dataset_id,
                status=terminal_status.value,
                rows_received=rows_received,
                rows_accepted=rows_accepted,
                rows_rejected=rows_rejected,
                lease_expires_at=None,
                completed_at=completed_at,
            )
        )
        result = self._session.execute(stmt)
        return result.rowcount == 1  # type: ignore[union-attr]

    def mark_failed(
        self,
        job_id: UUID,
        *,
        error_code: str,
        error_message: str,
        completed_at: datetime,
    ) -> bool:
        """Transition a ``pending`` or ``running`` job (without dataset) to ``failed``."""
        stmt = (
            update(DataImportJobModel)
            .where(
                DataImportJobModel.id == job_id,
                DataImportJobModel.status.in_(
                    (ImportJobStatus.PENDING.value, ImportJobStatus.RUNNING.value)
                ),
            )
            .values(
                status=ImportJobStatus.FAILED.value,
                error_code=error_code,
                error_message=error_message[:1024],
                lease_expires_at=None,
                completed_at=completed_at,
            )
        )
        result = self._session.execute(stmt)
        return result.rowcount == 1  # type: ignore[union-attr]

    def list_stale_running(
        self, *, now_utc: datetime, limit: int = 100
    ) -> Sequence[DataImportJobModel]:
        stmt = (
            select(DataImportJobModel)
            .where(
                DataImportJobModel.status == ImportJobStatus.RUNNING.value,
                DataImportJobModel.lease_expires_at.is_not(None),
                DataImportJobModel.lease_expires_at < now_utc,
            )
            .order_by(DataImportJobModel.lease_expires_at.asc())
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())
