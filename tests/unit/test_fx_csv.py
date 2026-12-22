"""Zero-infrastructure unit tests for Step 2.8 FX CSV parsing & validation."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from quantlab.market_data.providers.csv_provider import CsvRightsAttestation
from quantlab.market_data.providers.errors import MalformedResponseError
from quantlab.market_data.providers.fx_csv import (
    FxCsvColumnMapping,
    FxCsvIngestionRequest,
    parse_and_validate_fx_csv,
)
from quantlab.schemas import (
    BarConventionStatus,
    BarLabelConvention,
    ValidationOutcome,
)

UTC_NOW = datetime(2026, 12, 23, 10, 0, 0, tzinfo=UTC)


def _mapping() -> FxCsvColumnMapping:
    return FxCsvColumnMapping(
        base_currency="base_currency",
        quote_currency="quote_currency",
        rate="rate",
        timestamp="timestamp",
    )


def _att() -> CsvRightsAttestation:
    return CsvRightsAttestation(
        scope="internal_research_only",
        actor="owner",
        attested_at=UTC_NOW,
    )


def test_valid_fx_csv_preserves_exact_decimal_and_direction() -> None:
    raw = (
        b"base_currency,quote_currency,rate,timestamp\n"
        b"USD,PKR,280.123456789012345678,2026-12-22T10:00:00Z\n"
        b"BTC,USDT,95000.50,2026-12-23T10:00:00Z\n"
    )
    report = parse_and_validate_fx_csv(
        FxCsvIngestionRequest(
            raw_bytes=raw,
            column_mapping=_mapping(),
            rights_attestation=_att(),
            bar_label_convention=BarLabelConvention.OPEN,
            bar_convention_status=BarConventionStatus.CONFIRMED,
            retrieved_at=UTC_NOW,
        )
    )
    assert report.validation_result.outcome == ValidationOutcome.VALID
    assert report.accepted_count == 2
    assert report.records[0].base_currency == "USD"
    assert report.records[0].quote_currency == "PKR"
    assert report.records[0].rate == Decimal("280.123456789012345678")
    assert report.records[1].quote_currency == "USDT"
    assert report.records[0].is_inverted is False


def test_invalid_currencies_identical_pair_and_bad_rates_rejected() -> None:
    raw = (
        b"base_currency,quote_currency,rate,timestamp\n"
        b"USD,USD,1.0,2026-12-22T10:00:00Z\n"
        b"12,PKR,280.0,2026-12-22T10:00:00Z\n"
        b"USD,PKR,0,2026-12-22T10:00:00Z\n"
        b"USD,PKR,-5.25,2026-12-22T10:00:00Z\n"
        b"USD,PKR,NaN,2026-12-22T10:00:00Z\n"
    )
    report = parse_and_validate_fx_csv(
        FxCsvIngestionRequest(
            raw_bytes=raw,
            column_mapping=_mapping(),
            rights_attestation=_att(),
            retrieved_at=UTC_NOW,
        )
    )
    assert report.validation_result.outcome == ValidationOutcome.REJECTED
    assert report.rejected_count == 5
    codes = {i.rule_code for i in report.issues}
    assert "IDENTICAL_CURRENCY_PAIR" in codes
    assert "INVALID_BASE_CURRENCY" in codes
    assert "NON_POSITIVE_RATE" in codes


def test_duplicates_conflicts_and_out_of_order_flagged_without_repair() -> None:
    raw = (
        b"base_currency,quote_currency,rate,timestamp\n"
        b"USD,PKR,280.00,2026-12-22T10:00:00Z\n"
        b"USD,PKR,280.00,2026-12-22T10:00:00Z\n"
        b"USD,PKR,281.00,2026-12-22T10:00:00Z\n"
        b"USD,PKR,279.00,2026-12-21T10:00:00Z\n"
    )
    report = parse_and_validate_fx_csv(
        FxCsvIngestionRequest(
            raw_bytes=raw,
            column_mapping=_mapping(),
            rights_attestation=_att(),
            bar_label_convention=BarLabelConvention.OPEN,
            bar_convention_status=BarConventionStatus.CONFIRMED,
            retrieved_at=UTC_NOW,
        )
    )
    assert report.validation_result.outcome == ValidationOutcome.REJECTED
    codes = {i.rule_code for i in report.issues}
    assert "DUPLICATE_FX_TIMESTAMP" in codes
    assert "CONFLICTING_DUPLICATE_FX_RATE" in codes
    assert "OUT_OF_ORDER_TIMESTAMP" in codes
    assert [r.source_row_number for r in report.records] == [1, 2, 3, 4]


def test_date_only_unconfirmed_keeps_ts_utc_none_and_preserves_formulas() -> None:
    raw = (
        b"base_currency,quote_currency,rate,timestamp,note\n"
        b"USD,PKR,280.00,2026-12-22,=SUM(A1:A2)\n"
    )
    report = parse_and_validate_fx_csv(
        FxCsvIngestionRequest(
            raw_bytes=raw,
            column_mapping=_mapping(),
            rights_attestation=_att(),
            source_timezone="Asia/Karachi",
            bar_label_convention=BarLabelConvention.UNCONFIRMED,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            retrieved_at=UTC_NOW,
        )
    )
    assert report.records[0].ts_utc is None
    assert str(report.records[0].session_date) == "2026-12-22"
    assert report.records[0].raw_row["note"] == "=SUM(A1:A2)"
    assert report.effective_bar_convention_status == BarConventionStatus.UNCONFIRMED


def test_expected_pair_mismatch_and_missing_headers_rejected() -> None:
    raw = b"base_currency,quote_currency,rate,timestamp\nEUR,PKR,300.00,2026-12-22T10:00:00Z\n"
    report = parse_and_validate_fx_csv(
        FxCsvIngestionRequest(
            raw_bytes=raw,
            column_mapping=_mapping(),
            rights_attestation=_att(),
            expected_base_currency="USD",
            expected_quote_currency="PKR",
            retrieved_at=UTC_NOW,
        )
    )
    assert any(i.rule_code == "CURRENCY_PAIR_MISMATCH" for i in report.issues)

    with pytest.raises(MalformedResponseError, match="Missing required rate column"):
        parse_and_validate_fx_csv(
            FxCsvIngestionRequest(
                raw_bytes=b"base_currency,quote_currency,timestamp\n",
                column_mapping=_mapping(),
                rights_attestation=_att(),
            )
        )
