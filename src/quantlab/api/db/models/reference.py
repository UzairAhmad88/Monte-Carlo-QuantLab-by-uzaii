"""Reference-data ORM models (``quantlab`` schema)."""

from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from quantlab.api.db.base import QUANTLAB_SCHEMA, Base


class ExchangeModel(Base):
    __tablename__ = "exchanges"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    calendar_id: Mapped[str] = mapped_column(Text, nullable=False)


class MarketModel(Base):
    __tablename__ = "markets"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    exchange_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.exchanges.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    trading_convention: Mapped[str] = mapped_column(Text, nullable=False)


class InstrumentModel(Base):
    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("symbol", "market_id", name="uq_instruments_symbol_market_id"),
        CheckConstraint(
            "asset_class IN ('equity','crypto','metal','fx','index','fund')",
            name="asset_class",
        ),
        CheckConstraint(
            "availability IN ('enabled','pending_licence','disabled')",
            name="availability",
        ),
        CheckConstraint(
            "price_precision IS NULL OR price_precision >= 0",
            name="price_precision_non_negative",
        ),
        CheckConstraint(
            "tick_size IS NULL OR (tick_size > 0 "
            "AND tick_size <> 'NaN'::numeric "
            "AND tick_size <> 'Infinity'::numeric "
            "AND tick_size <> '-Infinity'::numeric)",
            name="tick_size_positive_finite",
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    asset_class: Mapped[str] = mapped_column(Text, nullable=False)
    market_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.markets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quote_currency: Mapped[str] = mapped_column(Text, nullable=False)
    price_precision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tick_size: Mapped[Decimal | None] = mapped_column(Numeric(64, 18), nullable=True)
    exchange_timezone: Mapped[str | None] = mapped_column(Text, nullable=True)
    calendar_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    availability: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="pending_licence"
    )


class DataProviderModel(Base):
    __tablename__ = "data_providers"
    __table_args__ = (
        CheckConstraint(
            "default_origin IN ('user_csv','synthetic','provider_api','licensed_vendor')",
            name="default_origin",
        ),
        CheckConstraint(
            "licence_status IN ('internal_only','pending','cleared','not_required')",
            name="licence_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    default_origin: Mapped[str] = mapped_column(Text, nullable=False)
    licence_status: Mapped[str] = mapped_column(Text, nullable=False)
    requires_auth: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rate_limit_spec: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)


class DataSourceModel(Base):
    __tablename__ = "data_sources"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "instrument_id",
            "provider_symbol",
            name="uq_data_sources_provider_instrument_symbol",
        ),
        CheckConstraint(
            "bar_label_convention IN ('open','close','unconfirmed')",
            name="bar_label_convention",
        ),
        CheckConstraint(
            "bar_convention_status IN ('confirmed','unconfirmed')",
            name="bar_convention_status",
        ),
        CheckConstraint(
            "(bar_label_convention = 'unconfirmed') = (bar_convention_status = 'unconfirmed')",
            name="convention_status_pairing",
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    provider_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.data_providers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    instrument_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(f"{QUANTLAB_SCHEMA}.instruments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    source_timezone: Mapped[str] = mapped_column(Text, nullable=False)
    bar_label_convention: Mapped[str] = mapped_column(Text, nullable=False)
    bar_convention_status: Mapped[str] = mapped_column(Text, nullable=False)


class CurrencyPairModel(Base):
    __tablename__ = "currency_pairs"
    __table_args__ = (
        UniqueConstraint(
            "base_currency",
            "quote_currency",
            name="uq_currency_pairs_base_quote",
        ),
        CheckConstraint("base_currency <> quote_currency", name="distinct_currencies"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    base_currency: Mapped[str] = mapped_column(Text, nullable=False)
    quote_currency: Mapped[str] = mapped_column(Text, nullable=False)
