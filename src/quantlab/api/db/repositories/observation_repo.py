"""OHLCV observation bulk-write & keyset-paginated read repository (no hidden commits)."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, insert, or_, select
from sqlalchemy.orm import Session

from quantlab.api.db.models import OhlcvObservationModel

DEFAULT_BATCH_SIZE = 2_000


class ObservationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def bulk_insert(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> int:
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1.")
        if not rows:
            return 0
        total = 0
        for start in range(0, len(rows), batch_size):
            chunk = rows[start : start + batch_size]
            self._session.execute(insert(OhlcvObservationModel), list(chunk))
            total += len(chunk)
        return total

    def list_raw(
        self,
        dataset_id: UUID,
        *,
        limit: int = 1_000,
        after_source_row: int | None = None,
    ) -> Sequence[OhlcvObservationModel]:
        stmt = select(OhlcvObservationModel).where(
            OhlcvObservationModel.dataset_id == dataset_id
        )
        if after_source_row is not None:
            stmt = stmt.where(OhlcvObservationModel.source_row_number > after_source_row)
        stmt = stmt.order_by(
            OhlcvObservationModel.source_row_number.asc(),
            OhlcvObservationModel.id.asc(),
        ).limit(limit)
        return list(self._session.scalars(stmt).all())

    def list_eligible(
        self,
        dataset_id: UUID,
        *,
        start_ts_utc: datetime | None = None,
        end_ts_utc: datetime | None = None,
        limit: int = 1_000,
        after_ts_utc: datetime | None = None,
        after_source_row: int | None = None,
    ) -> Sequence[OhlcvObservationModel]:
        """Return only ``accepted`` or ``warning`` observations (caller must verify 5 gates)."""
        stmt = select(OhlcvObservationModel).where(
            OhlcvObservationModel.dataset_id == dataset_id,
            OhlcvObservationModel.disposition.in_(("accepted", "warning")),
        )
        if start_ts_utc is not None:
            stmt = stmt.where(OhlcvObservationModel.ts_utc >= start_ts_utc)
        if end_ts_utc is not None:
            stmt = stmt.where(OhlcvObservationModel.ts_utc <= end_ts_utc)
        if after_ts_utc is not None and after_source_row is not None:
            stmt = stmt.where(
                or_(
                    OhlcvObservationModel.ts_utc > after_ts_utc,
                    and_(
                        OhlcvObservationModel.ts_utc == after_ts_utc,
                        OhlcvObservationModel.source_row_number > after_source_row,
                    ),
                )
            )
        elif after_source_row is not None:
            stmt = stmt.where(OhlcvObservationModel.source_row_number > after_source_row)
        stmt = stmt.order_by(
            OhlcvObservationModel.ts_utc.asc().nulls_last(),
            OhlcvObservationModel.source_row_number.asc(),
        ).limit(limit)
        return list(self._session.scalars(stmt).all())
