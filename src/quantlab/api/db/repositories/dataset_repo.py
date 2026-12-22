"""Immutable dataset & provenance repository (no hidden commits)."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from quantlab.api.db.models import DatasetModel, ProvenanceRecordModel


class DatasetRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_dataset(self, model: DatasetModel) -> None:
        self._session.add(model)

    def add_provenance(self, model: ProvenanceRecordModel) -> None:
        self._session.add(model)

    def get_by_id(self, dataset_id: UUID) -> DatasetModel | None:
        return self._session.get(DatasetModel, dataset_id)

    def get_provenance(self, dataset_id: UUID) -> ProvenanceRecordModel | None:
        return self._session.scalar(
            select(ProvenanceRecordModel).where(ProvenanceRecordModel.dataset_id == dataset_id)
        )

    def list_by_content_hash(self, content_hash: str) -> Sequence[DatasetModel]:
        stmt = (
            select(DatasetModel)
            .where(DatasetModel.content_hash == content_hash)
            .order_by(DatasetModel.retrieved_at.desc(), DatasetModel.id.desc())
        )
        return list(self._session.scalars(stmt).all())

    def list_by_instrument(
        self, instrument_id: UUID, *, frequency: str | None = None
    ) -> Sequence[DatasetModel]:
        stmt = select(DatasetModel).where(DatasetModel.instrument_id == instrument_id)
        if frequency is not None:
            stmt = stmt.where(DatasetModel.frequency == frequency)
        stmt = stmt.order_by(DatasetModel.retrieved_at.desc(), DatasetModel.id.desc())
        return list(self._session.scalars(stmt).all())

    def list_revisions(self, parent_dataset_id: UUID) -> Sequence[DatasetModel]:
        stmt = (
            select(DatasetModel)
            .where(DatasetModel.parent_dataset_id == parent_dataset_id)
            .order_by(DatasetModel.version_number.asc(), DatasetModel.id.asc())
        )
        return list(self._session.scalars(stmt).all())
