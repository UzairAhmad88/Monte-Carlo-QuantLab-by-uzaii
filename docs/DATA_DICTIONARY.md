# Data Dictionary

Version 0.2 (Phase 0 specification; the database schema is implemented in Phase 2). Rules that hold everywhere:
- All timestamps are stored in UTC (`timestamptz`); exchange-local time is derived from `exchange_timezone`.
- Never invent observations for holidays or missing provider data.
- USDT is not USD (ADR-004).

## 1. Enumerations

| Enum | Values |
|---|---|
| `asset_class` | `equity`, `commodity`, `crypto`, `fx`, `index`, `etf` (scaffold's `metal` → `commodity`, finding F-13) |
| `data_kind` | `live`, `delayed`, `historical`, `synthetic`, `user_supplied` |
| `frequency` | `1m`, `5m`, `15m`, `1h`, `1d`, `1w`, `1mo` (v1 supports `1d`) |
| `adjustment` | `raw`, `split_adjusted`, `total_return` (splits + dividends) |
| `validation_status` | `pending`, `passed`, `passed_with_warnings`, `failed` |
| `availability` | `enabled`, `disabled`, `pending_licence` |

## 2. Instrument

| Field | Type | Notes |
|---|---|---|
| `instrument_id` | UUID | Internal key |
| `symbol` | str | Canonical, unique (e.g. `PSO`, `XAUUSD`) |
| `display_name` | str | |
| `asset_class` | enum | |
| `exchange` | str | `PSX`, `OTC`, `BINANCE` … |
| `base_currency` / `quote_currency` | ISO-4217-like code | Equities: base = null, quote = trading currency |
| `exchange_timezone` | IANA tz | |
| `calendar_id` | str | References a calendar definition |
| `price_precision` | int | Decimal places for display/rounding (≠ storage precision) |
| `tick_size` | decimal | Verified per source |
| `daily_close_convention` | str | e.g. exchange close; `17:00 America/New_York`; `00:00 UTC` |
| `availability` | enum | |
| `conventions` | JSON | Lot size, settlement, short-selling flags, etc. |
| `provider_symbols` | relation | `(provider_id, provider_symbol, valid_from, valid_to)` |

### 2.1 Registry v1 (proposed, ADR-006; ★ = verify against source in Phase 2)

| symbol | display_name | class | exchange | quote | tz | calendar | close convention | precision |
|---|---|---|---|---|---|---|---|---|
| PSO | Pakistan State Oil Company Ltd | equity | PSX | PKR | Asia/Karachi | PSX | exchange close | 2★ |
| HBL | Habib Bank Ltd | equity | PSX | PKR | Asia/Karachi | PSX | exchange close | 2★ |
| OGDC | Oil & Gas Development Company Ltd | equity | PSX | PKR | Asia/Karachi | PSX | exchange close | 2★ |
| MEBL | Meezan Bank Ltd | equity | PSX | PKR | Asia/Karachi | PSX | exchange close | 2★ |
| XAUUSD | Gold spot / US Dollar (vendor OTC) | commodity | OTC | USD (base XAU) | America/New_York | OTC_24x5 | 17:00 America/New_York★ | 2★ |
| BTCUSDT | Bitcoin / Tether | crypto | BINANCE | USDT (base BTC) | UTC | CRYPTO_24x7 | 00:00 UTC | 2★ |
| ETHUSDT | Ether / Tether | crypto | BINANCE | USDT (base ETH) | UTC | CRYPTO_24x7 | 00:00 UTC | 2★ |

Future (registered, `disabled`): AAPL, MSFT, NVDA, XAGUSD, EURUSD and other PSX equities.

## 3. Dataset (provenance)

| Field | Notes |
|---|---|
| `dataset_id`, `version` | Immutable; a refresh creates a new version |
| `instrument_id`, `provider_id`, `provider_symbol` | |
| `data_kind`, `frequency`, `adjustment` | Enums above |
| `quote_currency` | |
| `coverage_start_utc`, `coverage_end_utc` | |
| `retrieved_at_utc` | Retrieval time (distinct from observation time) |
| `source_reference` | Endpoint/file name, request params (no secrets) |
| `licence_id` | Licence that governs use/display; null ⇒ internal only |
| `content_hash` | SHA-256 of canonical rows |
| `validation_status`, `quality_report` | Results of FR-MD-06 checks |
| `created_by` | User (for uploads) |

## 4. Canonical OHLCV bar

| Field | Type | Notes |
|---|---|---|
| `dataset_id` | UUID | |
| `ts_utc` | timestamptz | Bar **open** time in UTC; convention fixed per frequency |
| `session_date` | date | Trading date on the instrument calendar |
| `open`, `high`, `low`, `close` | numeric | > 0; `low ≤ min(open, close) ≤ max(open, close) ≤ high`; no NaN |
| `volume` | numeric, nullable | Null where meaningless (e.g. OTC gold); never fabricated |
| `source_ts` | timestamptz | Provider timestamp as received |

## 5. Corporate action

`instrument_id`, `type` (split, cash_dividend, stock_dividend/bonus, rights), `ex_date`, `ratio` / `amount`,
`currency`, `source`, `retrieved_at_utc`. PSX bonus and rights issues are common and must be modelled.

## 6. Run (see ADR-012)

`run_id` (UUIDv7), `parent_run_id`, `user_id`, `kind`, `model_name`, `model_version`, `measure` (P/Q), `parameters`
(JSON), `dataset_refs` (ids + hashes), `seed_entropy`, `n_paths`, `time_grid`, `currency`, `engine_version`, `git_commit`,
`library_versions`, `started_at_utc`, `finished_at_utc`, `status`, `result_ref`, `validation_status`.
