"""Export all ORM models so Alembic and metadata inspection register every table."""

from quantlab.api.db.models.governance import (
    DataImportJobModel,
    DataQualityIssueModel,
    ProvenanceRecordModel,
    ValidationResultModel,
    ValidationRunSummaryModel,
)
from quantlab.api.db.models.market_data import (
    DatasetModel,
    FxRateModel,
    OhlcvObservationModel,
)
from quantlab.api.db.models.reference import (
    CurrencyPairModel,
    DataProviderModel,
    DataSourceModel,
    ExchangeModel,
    InstrumentModel,
    MarketModel,
)

__all__ = [
    "CurrencyPairModel",
    "DataImportJobModel",
    "DataProviderModel",
    "DataQualityIssueModel",
    "DataSourceModel",
    "DatasetModel",
    "ExchangeModel",
    "FxRateModel",
    "InstrumentModel",
    "MarketModel",
    "OhlcvObservationModel",
    "ProvenanceRecordModel",
    "ValidationResultModel",
    "ValidationRunSummaryModel",
]
