"""Offline, deterministic unit & adversarial tests for Step 2.3 CSV provider."""

from datetime import datetime, timezone
import hashlib
from types import MappingProxyType
import uuid

import pytest
from pydantic import ValidationError

from quantlab.market_data.providers import (
    BaseDataProvider,
    CsvAcquisitionRequest,
    CsvColumnMapping,
    CsvMarketDataProvider,
    CsvParseOptions,
    CsvRightsAttestation,
    DEFAULT_MAX_CELL_LENGTH,
    DEFAULT_MAX_COLUMNS,
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    EntitlementRestrictedError,
    HARD_MAX_CELL_LENGTH,
    HARD_MAX_COLUMNS,
    HARD_MAX_FILE_BYTES,
    HARD_MAX_ROWS,
    HistoricalBarFetcher,
    InvalidSourceMetadataError,
    MalformedResponseError,
    SymbolMapping,
    compute_raw_sha256,
    decode_csv_bytes,
    sanitize_filename,
    serialize_canonical_json,
    to_json_compatible,
)
from quantlab.schemas import (
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    LicenceStatus,
    TemporalClass,
)

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)


def _make_mapping(**overrides: object) -> SymbolMapping:
    data: dict[str, object] = {
        "instrument_id": uuid.uuid4(),
        "canonical_symbol": "PSO",
        "provider_code": "user_csv",
        "provider_symbol": "PSO",
        "declared_source_timezone": None,
        "bar_label_convention": BarLabelConvention.UNCONFIRMED,
        "bar_convention_status": BarConventionStatus.UNCONFIRMED,
    }
    data.update(overrides)
    return SymbolMapping(**data)


def _make_attestation(**overrides: object) -> CsvRightsAttestation:
    data: dict[str, object] = {
        "scope": "internal_research_only",
        "actor": "owner",
        "attested_at": UTC_NOW,
        "note": "User-supplied daily research CSV.",
    }
    data.update(overrides)
    return CsvRightsAttestation(**data)


def _make_col_map(**overrides: object) -> CsvColumnMapping:
    data: dict[str, object] = {
        "timestamp": "Date",
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume",
    }
    data.update(overrides)
    return CsvColumnMapping(**data)


def _make_request(raw_bytes: bytes, **overrides: object) -> CsvAcquisitionRequest:
    data: dict[str, object] = {
        "raw_bytes": raw_bytes,
        "file_name": "pso.csv",
        "mapping": _make_mapping(),
        "temporal_class": TemporalClass.HISTORICAL,
        "frequency": Frequency.D1,
        "source_timezone": None,
        "bar_label_convention": BarLabelConvention.UNCONFIRMED,
        "bar_convention_status": BarConventionStatus.UNCONFIRMED,
        "column_mapping": _make_col_map(),
        "parse_options": CsvParseOptions(),
        "rights_attestation": _make_attestation(),
        "declares_no_volume": False,
        "retrieved_at": UTC_NOW,
    }
    data.update(overrides)
    return CsvAcquisitionRequest(**data)


# ---------------------------------------------------------------------------
# A. Successful acquisition & B. Raw preservation
# ---------------------------------------------------------------------------


def test_provider_implements_base_only_not_fetcher() -> None:
    provider = CsvMarketDataProvider()
    assert isinstance(provider, BaseDataProvider)
    assert not isinstance(provider, HistoricalBarFetcher)
    assert provider.provider_code == "user_csv"
    assert provider.default_origin == DataOrigin.USER_CSV
    assert provider.licence_status == LicenceStatus.CLEARED
    caps = provider.describe_capabilities()
    assert caps.supports_file_upload is True
    assert caps.supports_historical_fetch is False


@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_valid_delimiters_and_unmapped_column_preservation(delimiter: str) -> None:
    csv_text = (
        f"Date{delimiter}Open{delimiter}High{delimiter}Low{delimiter}Close{delimiter}Volume{delimiter}ExtraNote\n"
        f"2026-12-22{delimiter}100.50{delimiter}105.00{delimiter}99.00{delimiter}102.25{delimiter}12500{delimiter}\"quoted{delimiter}note\"\n"
        f"2026-12-20{delimiter}101.00{delimiter}102.00{delimiter}100.00{delimiter}101.50{delimiter}0{delimiter}row2\n"
    )
    raw = csv_text.encode("utf-8")
    res = CsvMarketDataProvider().acquire_from_bytes(
        _make_request(raw, parse_options=CsvParseOptions(delimiter=delimiter))
    )

    assert res.data_origin == DataOrigin.USER_CSV
    assert res.is_synthetic is False
    assert res.temporal_class == TemporalClass.HISTORICAL
    assert res.source_metadata["content_sha256"] == hashlib.sha256(raw).hexdigest()
    assert res.source_metadata["had_utf8_bom"] is False
    assert list(res.source_metadata["header_row_original"]) == [
        "Date",
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
        "ExtraNote",
    ]
    # Exact order & row numbers preserved (NOT sorted!)
    assert [b.source_row_number for b in res.raw_bars] == [1, 2]
    assert [b.source_timestamp for b in res.raw_bars] == ["2026-12-22", "2026-12-20"]
    # Unmapped column preserved verbatim
    assert res.raw_bars[0].payload["columns"]["ExtraNote"] == f"quoted{delimiter}note"
    assert res.raw_bars[1].payload["columns"]["ExtraNote"] == "row2"
    # Raw numeric strings preserved verbatim
    assert res.raw_bars[0].payload["open"] == "100.50"
    assert res.raw_bars[1].payload["volume"] == "0"


def test_utf8_bom_included_in_raw_sha256() -> None:
    body = b"Date,Open,High,Low,Close,Volume\r\n2026-12-22,1,2,1,2,3\r\n"
    raw = b"\xef\xbb\xbf" + body
    res = CsvMarketDataProvider().acquire_from_bytes(_make_request(raw))
    assert res.source_metadata["had_utf8_bom"] is True
    assert res.source_metadata["content_sha256"] == compute_raw_sha256(raw)
    assert res.source_metadata["content_sha256"] != compute_raw_sha256(body)


def test_case_insensitive_header_matching_preserves_original_header() -> None:
    raw = b" date , open , HIGH , Low , cLoSe , VOL \n2026-12-22,10,12,9,11,500\n"
    col_map = CsvColumnMapping(
        timestamp="DATE", open="Open", high="high", low="low", close="close", volume="vol"
    )
    res = CsvMarketDataProvider().acquire_from_bytes(_make_request(raw, column_mapping=col_map))
    assert list(res.source_metadata["header_row_original"]) == [
        " date ",
        " open ",
        " HIGH ",
        " Low ",
        " cLoSe ",
        " VOL ",
    ]
    assert res.raw_bars[0].payload["columns"][" open "] == "10"


# ---------------------------------------------------------------------------
# C. Classification & rights attestation
# ---------------------------------------------------------------------------


def test_temporal_class_and_rights_attestation_required() -> None:
    raw = b"Date,Open,High,Low,Close,Volume\n2026-12-22,10,12,9,11,5\n"
    with pytest.raises(ValidationError):
        _make_request(raw, temporal_class=TemporalClass.NOT_APPLICABLE)

    # Permitted internal-use scopes succeed
    for permitted in ("internal_research_only", "internal_analytical_use"):
        res = CsvMarketDataProvider().acquire_from_bytes(
            _make_request(raw, rights_attestation=_make_attestation(scope=permitted))
        )
        att = res.source_metadata["rights_attestation"]
        assert att["kind"] == "user_assertion_internal_use_only"
        assert att["is_commercial_licence"] is False
        assert att["scope"] == permitted

    # Blank actor & naive attested_at rejected
    with pytest.raises(ValidationError):
        _make_attestation(actor="   ")
    with pytest.raises(ValidationError):
        _make_attestation(attested_at=datetime(2026, 12, 22, 10, 0, 0))  # naive


@pytest.mark.parametrize(
    "bad_scope",
    [
        "",
        "   ",
        "commercial_redistribution",
        "resale",
        "public_display",
        "sublicensing",
        "external_distribution",
        "unknown_scope",
    ],
)
def test_unsupported_rights_attestation_scopes_rejected(bad_scope: str) -> None:
    with pytest.raises(
        ValidationError,
        match="Unsupported rights attestation scope|must not be blank|at least 1 character",
    ):
        _make_attestation(scope=bad_scope)


def test_acquire_fails_closed_on_bypassed_invalid_attestation_and_capability_nuance() -> None:
    raw = b"Date,Open,High,Low,Close,Volume\n2026-12-22,10,12,9,11,5\n"
    provider = CsvMarketDataProvider()
    caps = provider.describe_capabilities()
    dumped = caps.model_dump()
    # Runtime capability object explicitly exposes conditional attestation & no redistribution
    assert dumped["licence_status"] == LicenceStatus.CLEARED
    assert dumped["requires_request_attestation"] is True
    assert dumped["commercial_redistribution_permitted"] is False
    assert "conditional" in (provider.describe_capabilities.__doc__ or "").lower()

    valid_req = _make_request(raw)
    missing_att_req = CsvAcquisitionRequest.model_construct(
        **{**valid_req.model_dump(), "rights_attestation": None}
    )
    with pytest.raises(EntitlementRestrictedError) as exc_info:
        provider.acquire_from_bytes(missing_att_req)
    assert exc_info.value.retryable is False

    wrong_type_req = CsvAcquisitionRequest.model_construct(
        **{**valid_req.model_dump(), "rights_attestation": {"scope": "internal_research_only"}}
    )
    with pytest.raises(EntitlementRestrictedError):
        provider.acquire_from_bytes(wrong_type_req)

    bypassed_att = CsvRightsAttestation.model_construct(
        scope="commercial_redistribution",
        actor="owner",
        attested_at=UTC_NOW,
        note=None,
    )
    bad_scope_req = CsvAcquisitionRequest.model_construct(
        **{**valid_req.model_dump(), "rights_attestation": bypassed_att}
    )
    with pytest.raises(EntitlementRestrictedError) as exc_info2:
        provider.acquire_from_bytes(bad_scope_req)
    assert exc_info2.value.retryable is False


def test_rfc4180_escaped_double_quotes_preserved() -> None:
    raw = (
        b'Date,Open,High,Low,Close,Volume,Issuer\n'
        b'2026-12-22,100.00,105.00,99.00,102.00,500,"Company ""Alpha"""\n'
        b'2026-12-23,102.00,106.00,101.00,104.00,600,PlainIssuer\n'
    )
    res = CsvMarketDataProvider().acquire_from_bytes(_make_request(raw))
    assert len(res.raw_bars) == 2
    assert res.raw_bars[0].payload["columns"]["Issuer"] == 'Company "Alpha"'
    assert res.raw_bars[0].payload["close"] == "102.00"
    assert res.raw_bars[1].payload["columns"]["Issuer"] == "PlainIssuer"
    assert res.raw_bars[1].source_row_number == 2


# ---------------------------------------------------------------------------
# D. Mapping & parsing errors
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_raw",
    [
        b"",
        b"Date,Open,High,Low,Close,Volume\n",  # header only
        b"Date,Open,High,Low,Close,Volume\n\x00bad\n",  # null byte
        b"Date,Open,High,Low,Close,Volume\n\xff\xfe\n",  # invalid UTF-8
        b"Date,Open,Open,Low,Close,Volume\n2026-12-22,1,2,1,2,3\n",  # duplicate header
        b"Date,Open,High,Low,Close,Volume\n2026-12-22,1,2\n",  # short row
        b"Date,Open,High,Low,Close,Volume\n,1,2,1,2,3\n",  # empty timestamp
        b'Date,Open,High,Low,Close,Volume\n"2026-12-22,1,2,1,2,3\n',  # unclosed quote
        b"Date,Open,High,Close,Volume\n2026-12-22,1,2,2,3\n",  # missing Low
    ],
)
def test_malformed_csv_rejected_deterministically(bad_raw: bytes) -> None:
    with pytest.raises(MalformedResponseError) as exc_info:
        CsvMarketDataProvider().acquire_from_bytes(_make_request(bad_raw))
    assert exc_info.value.retryable is False


def test_duplicate_column_mapping_and_bad_delimiter_rejected() -> None:
    with pytest.raises(ValidationError):
        CsvColumnMapping(
            timestamp="Date", open="date", high="High", low="Low", close="Close"
        )
    with pytest.raises(ValidationError):
        CsvParseOptions(delimiter="|")


# ---------------------------------------------------------------------------
# E. Timestamp, timezone & metadata conflict semantics
# ---------------------------------------------------------------------------


def test_timestamps_preserved_and_metadata_conflicts_rejected() -> None:
    raw = (
        b"Date,Open,High,Low,Close,Volume\n"
        b"2026-12-22T15:00:00+05:00,10,12,9,11,100\n"
        b"2026-12-22T10:00:00Z,10,12,9,11,100\n"
        b"2026-12-22,10,12,9,11,100\n"
    )
    res = CsvMarketDataProvider().acquire_from_bytes(_make_request(raw))
    assert res.source_timezone is None  # never defaulted to UTC
    assert [b.source_timestamp for b in res.raw_bars] == [
        "2026-12-22T15:00:00+05:00",
        "2026-12-22T10:00:00Z",
        "2026-12-22",
    ]
    assert res.bar_label_convention == BarLabelConvention.UNCONFIRMED
    assert res.bar_convention_status == BarConventionStatus.UNCONFIRMED

    # Conflicting explicit timezone raises InvalidSourceMetadataError
    with pytest.raises(InvalidSourceMetadataError, match="source_timezone"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(
                raw,
                source_timezone="UTC",
                mapping=_make_mapping(declared_source_timezone="Asia/Karachi"),
            )
        )


# ---------------------------------------------------------------------------
# F. Numeric strings, formula-like content & nullable volume semantics
# ---------------------------------------------------------------------------


def test_numeric_formula_and_geometry_preserved_without_silent_repair() -> None:
    raw = (
        b"Date,Open,High,Low,Close,Volume,Note\n"
        b"2026-12-22,123.4567890123456789,90.00,110.00,-5.0,1.25e4,=CMD()\n"
        b"2026-12-22,NaN,Infinity,abc,,0,@SUM(1)\n"
        b"2026-12-23,10,12,9,11,,bad\n"
    )
    res = CsvMarketDataProvider().acquire_from_bytes(_make_request(raw))
    r1, r2, r3 = res.raw_bars
    assert r1.payload["open"] == "123.4567890123456789"
    assert r1.payload["high"] == "90.00"
    assert r1.payload["low"] == "110.00"
    assert r1.payload["close"] == "-5.0"
    assert r1.payload["volume"] == "1.25e4"
    assert r1.payload["columns"]["Note"] == "=CMD()"
    assert r2.payload["open"] == "NaN"
    assert r2.payload["high"] == "Infinity"
    assert r2.payload["low"] == "abc"
    assert r2.payload["close"] == ""
    assert r2.payload["volume"] == "0"
    assert r2.payload["columns"]["Note"] == "@SUM(1)"
    assert r3.payload["volume"] == ""  # distinct from "0" and None!


def test_omitted_volume_with_declared_no_volume() -> None:
    raw = b"Date,Open,High,Low,Close\n2026-12-22,2500.5,2510.0,2490.0,2505.0\n"
    col_map = CsvColumnMapping(
        timestamp="Date", open="Open", high="High", low="Low", close="Close", volume=None
    )
    res = CsvMarketDataProvider().acquire_from_bytes(
        _make_request(raw, column_mapping=col_map, declares_no_volume=True)
    )
    assert res.declares_no_volume is True
    assert res.raw_bars[0].payload["volume"] is None

    # Without declares_no_volume=True, must fail loudly
    with pytest.raises(InvalidSourceMetadataError, match="declares_no_volume"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(raw, column_mapping=col_map, declares_no_volume=False)
        )


# ---------------------------------------------------------------------------
# G. Resource limits & hard upper bounds
# ---------------------------------------------------------------------------


def test_resource_limit_defaults_and_hard_caps() -> None:
    opts = CsvParseOptions()
    assert opts.max_file_bytes == DEFAULT_MAX_FILE_BYTES == 10 * 1024 * 1024
    assert opts.max_rows == DEFAULT_MAX_ROWS == 100_000
    assert opts.max_columns == DEFAULT_MAX_COLUMNS == 64
    assert opts.max_cell_length == DEFAULT_MAX_CELL_LENGTH == 1_024

    for kwargs in (
        {"max_file_bytes": HARD_MAX_FILE_BYTES + 1},
        {"max_rows": HARD_MAX_ROWS + 1},
        {"max_columns": HARD_MAX_COLUMNS + 1},
        {"max_cell_length": HARD_MAX_CELL_LENGTH + 1},
        {"max_file_bytes": 0},
        {"max_rows": 0},
    ):
        with pytest.raises(ValidationError):
            CsvParseOptions(**kwargs)

    # Header excluded from data-row count: max_rows=2 allows header + 2 rows, rejects 3
    two_rows = b"Date,Open,High,Low,Close,Volume\n2026-12-21,1,2,1,2,3\n2026-12-22,1,2,1,2,3\n"
    res = CsvMarketDataProvider().acquire_from_bytes(
        _make_request(two_rows, parse_options=CsvParseOptions(max_rows=2))
    )
    assert len(res.raw_bars) == 2

    three_rows = two_rows + b"2026-12-23,1,2,1,2,3\n"
    with pytest.raises(MalformedResponseError, match="max_rows"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(three_rows, parse_options=CsvParseOptions(max_rows=2))
        )

    # max_file_bytes enforced before decode
    with pytest.raises(MalformedResponseError, match="max_file_bytes"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(two_rows, parse_options=CsvParseOptions(max_file_bytes=10))
        )

    # max_columns enforced
    with pytest.raises(MalformedResponseError, match="max_columns"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(two_rows, parse_options=CsvParseOptions(max_columns=5))
        )

    # max_cell_length enforced
    with pytest.raises(MalformedResponseError, match="max_cell_length"):
        CsvMarketDataProvider().acquire_from_bytes(
            _make_request(two_rows, parse_options=CsvParseOptions(max_cell_length=5))
        )


# ---------------------------------------------------------------------------
# H. Security, filename hygiene, immutability & serialization
# ---------------------------------------------------------------------------


def test_filename_sanitization_and_deep_immutability() -> None:
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("C:\\secret\\pso\x00.csv") == "pso.csv"
    assert sanitize_filename("..") == "upload.csv"

    raw = b"Date,Open,High,Low,Close,Volume\n2026-12-22,10,12,9,11,100\n"
    res = CsvMarketDataProvider().acquire_from_bytes(
        _make_request(raw, file_name="../../dir/pso.csv")
    )
    assert res.source_metadata["file_name"] == "pso.csv"
    assert isinstance(res.raw_bars[0].payload, MappingProxyType)
    assert isinstance(res.raw_bars[0].payload["columns"], MappingProxyType)
    assert isinstance(res.source_metadata, MappingProxyType)

    with pytest.raises(TypeError):
        res.raw_bars[0].payload["open"] = "999"  # type: ignore[index]
    with pytest.raises(TypeError):
        res.raw_bars[0].payload["columns"]["Date"] = "mutated"  # type: ignore[index]

    plain = to_json_compatible(res.raw_bars[0].payload)
    assert isinstance(plain, dict)
    assert isinstance(plain["columns"], dict)
    canonical = serialize_canonical_json(res.raw_bars[0].payload)
    assert '"open":"10"' in canonical

    # decode helper rejects null bytes
    with pytest.raises(MalformedResponseError):
        decode_csv_bytes(b"a\x00b")
