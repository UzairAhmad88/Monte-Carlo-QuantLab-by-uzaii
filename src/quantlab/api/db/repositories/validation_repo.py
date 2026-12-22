"""Append-only validation history & immutable quality-issue repository (no hidden commits)."""

from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from quantlab.api.db.models import (
    DataQualityIssueModel,
    ValidationResultModel,
    ValidationRunSummaryModel,
)

DEFAULT_ISSUE_BATCH_SIZE = 2_000


class ValidationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_result(self, result: ValidationResultModel) -> None:
        self._session.add(result)

    def add_summary(self, summary: ValidationRunSummaryModel) -> None:
        self._session.add(summary)

    def bulk_insert_issues(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        batch_size: int = DEFAULT_ISSUE_BATCH_SIZE,
    ) -> int:
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1.")
        if not rows:
            return 0
        total = 0
        for start in range(0, len(rows), batch_size):
            chunk = rows[start : start + batch_size]
            self._session.execute(insert(DataQualityIssueModel), list(chunk))
            total += len(chunk)
        return total

    def get_latest_result_with_summary(
        self, dataset_id: UUID
    ) -> tuple[ValidationResultModel, ValidationRunSummaryModel | None] | None:
        """Deterministically pick latest append-only result: ``(checked_at DESC, id DESC)``."""
        stmt = (
            select(ValidationResultModel, ValidationRunSummaryModel)
            .outerjoin(
                ValidationRunSummaryModel,
                ValidationRunSummaryModel.validation_result_id == ValidationResultModel.id,
            )
            .where(ValidationResultModel.dataset_id == dataset_id)
            .order_by(
                ValidationResultModel.checked_at.desc(),
                ValidationResultModel.id.desc(),
            )
            .limit(1)
        )
        row = self._session.execute(stmt).first()
        if row is None:
            return None
        return (row[0], row[1])

    def list_history(self, dataset_id: UUID) -> Sequence[ValidationResultModel]:
        stmt = (
            select(ValidationResultModel)
            .where(ValidationResultModel.dataset_id == dataset_id)
            .order_by(
                ValidationResultModel.checked_at.desc(),
                ValidationResultModel.id.desc(),
            )
        )
        return list(self._session.scalars(stmt).all())

    def list_issues(
        self,
        validation_result_id: UUID,
        *,
        severity: str | None = None,
    ) -> Sequence[DataQualityIssueModel]:
        stmt = select(DataQualityIssueModel).where(
            DataQualityIssueModel.validation_result_id == validation_result_id
        )
        if severity is not None:
            stmt = stmt.where(DataQualityIssueModel.severity == severity)
        stmt = stmt.order_by(
            DataQualityIssueModel.row_number.asc().nulls_last(),
            DataQualityIssueModel.id.asc(),
        )
        return list(self._session.scalars(stmt).all())
