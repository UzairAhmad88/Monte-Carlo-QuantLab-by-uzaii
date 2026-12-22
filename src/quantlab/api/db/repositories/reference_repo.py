"""Reference-data repository (no hidden commits)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from quantlab.api.db.models import (
    CurrencyPairModel,
    DataProviderModel,
    DataSourceModel,
    ExchangeModel,
    InstrumentModel,
    MarketModel,
)


class ReferenceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_exchange_by_code(self, code: str) -> ExchangeModel | None:
        return self._session.scalar(select(ExchangeModel).where(ExchangeModel.code == code))

    def get_market_by_code(self, code: str) -> MarketModel | None:
        return self._session.scalar(select(MarketModel).where(MarketModel.code == code))

    def get_instrument_by_id(self, instrument_id: UUID) -> InstrumentModel | None:
        return self._session.get(InstrumentModel, instrument_id)

    def get_instrument_by_symbol_and_market(
        self, symbol: str, market_id: UUID
    ) -> InstrumentModel | None:
        return self._session.scalar(
            select(InstrumentModel).where(
                InstrumentModel.symbol == symbol,
                InstrumentModel.market_id == market_id,
            )
        )

    def get_provider_by_id(self, provider_id: UUID) -> DataProviderModel | None:
        return self._session.get(DataProviderModel, provider_id)

    def get_provider_by_code(self, code: str) -> DataProviderModel | None:
        return self._session.scalar(
            select(DataProviderModel).where(DataProviderModel.code == code)
        )

    def get_data_source(
        self, provider_id: UUID, instrument_id: UUID, provider_symbol: str
    ) -> DataSourceModel | None:
        return self._session.scalar(
            select(DataSourceModel).where(
                DataSourceModel.provider_id == provider_id,
                DataSourceModel.instrument_id == instrument_id,
                DataSourceModel.provider_symbol == provider_symbol,
            )
        )

    def get_currency_pair(
        self, base_currency: str, quote_currency: str
    ) -> CurrencyPairModel | None:
        return self._session.scalar(
            select(CurrencyPairModel).where(
                CurrencyPairModel.base_currency == base_currency,
                CurrencyPairModel.quote_currency == quote_currency,
            )
        )
