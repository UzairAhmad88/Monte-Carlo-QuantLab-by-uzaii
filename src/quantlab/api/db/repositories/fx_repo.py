"""Immutable FX rate repository (no hidden commits)."""

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from quantlab.api.db.models import CurrencyPairModel, FxRateModel

DEFAULT_FX_BATCH_SIZE = 2_000


class FxRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_pair(self, base_currency: str, quote_currency: str) -> CurrencyPairModel | None:
        return self._session.scalar(
            select(CurrencyPairModel).where(
                CurrencyPairModel.base_currency == base_currency,
                CurrencyPairModel.quote_currency == quote_currency,
            )
        )

    def add_pair(self, model: CurrencyPairModel) -> None:
        self._session.add(model)

    def bulk_insert_rates(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        batch_size: int = DEFAULT_FX_BATCH_SIZE,
    ) -> int:
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1.")
        if not rows:
            return 0
        total = 0
        for start in range(0, len(rows), batch_size):
            chunk = rows[start : start + batch_size]
            self._session.execute(insert(FxRateModel), list(chunk))
            total += len(chunk)
        return total
