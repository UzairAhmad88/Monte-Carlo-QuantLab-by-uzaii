# Licensing and Commercial Rights Matrix

Built directly from `docs/market-data/PROVIDER_RESEARCH.md`. Distinguishes seven rights categories that are
**not interchangeable**: (1) API/page accessibility, (2) personal use, (3) internal commercial use, (4) display
rights, (5) redistribution rights, (6) derived-data rights, (7) storage/caching rights — plus attribution and
additional cost. `UNKNOWN` means evidence is insufficient, not that the right is assumed absent or present.
No legal conclusion is drawn; this is an engineering/commercial planning input, cross-referenced to
`docs/DECISIONS.md` ADR-008 and `docs/RISK_REGISTER.md` R-01/R-02/R-03/R-22, not a replacement for either.

## 1. Matrix

| Provider / Market | Accessible (tech) | Personal use | Internal commercial | Display rights | Redistribution | Derived-data rights | Storage/caching | User-uploaded data | Attribution required | Additional cost |
|---|---|---|---|---|---|---|---|---|---|---|
| **Binance public klines** (BTCUSDT/ETHUSDT) | Yes, confirmed | Permitted (public endpoint, no key) | **UNKNOWN** — no clause text confirmed (`PROVIDER_RESEARCH.md §A.3`) | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | None published (free API) |
| **Binance Vision bulk data** | Yes | Governed by Vision Dataset Terms — **text not extracted** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** — prior-pass evidence suggests a project-naming restriction exists; not confirmed this pass | **UNKNOWN** | **UNKNOWN** | N/A | Possibly — "Binance"/"Vision" name restriction reported, unconfirmed | None published |
| **PSX — direct/any redistribution** | Website: yes (browsing); data feed: no (vendor/licence only) | N/A (not a consumer product) | **No** without a PSX licence | **No** without a PSX licence (explicit legal notice, `PROVIDER_RESEARCH.md §B.2`) | **No** without PSX prior approval and licence (explicit) | **No** — legal notice explicitly covers "derived data" | **UNKNOWN** — not addressed on pages read | N/A | Not addressed; presumably required under any licence | **UNKNOWN** — no published pricing anywhere; contact `marketdatarequest@psx.com.pk` |
| **PSX via CapitalStake** (named, PSX-corroborated vendor) | Via CapitalStake's own API/contract | N/A | **UNKNOWN** — no terms published; contact-sales only | **UNKNOWN** | **UNKNOWN** — depends on CapitalStake's own sub-licence scope from PSX | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | Unpublished — contact-sales; academic discount mentioned |
| **PSX via Twelve Data** | Yes, confirmed coverage (XKAR) | N/A | Yes, on a **Business** plan (Venture+) — "licensed for commercial use, including showing the data to customers… subject to exchange licensing" | **Yes**, on Business plan, subject to exchange licensing (i.e., still ultimately gated by PSX's own permission per the quoted caveat) | **No** — explicitly requires a separate agreement | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** — no attribution clause found on the pricing page itself; check full ToS | Venture from **$149/mo** (monthly) / **$124/mo** (annual); **plus** an unconfirmed "additional approval for non-US data" requirement |
| **PSX via EODHD** | **UNKNOWN whether PSX is covered at all** | N/A | **UNKNOWN** | **UNKNOWN** | Explicitly prohibited for Non-Professional Users; Professional-User (commercial) terms not published | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | Published personal tiers $0–$99.99/mo; commercial/B2B pricing unpublished |
| **LBMA Gold Price (benchmark)** | Price itself publicly visible; historical tables behind a member portal | **No** — any valuation/pricing/transactional use requires an IBA usage licence (explicit) | **No** without an IBA licence | **No** without an IBA licence | **No** without an IBA licence | **No** without an IBA licence | **UNKNOWN** | N/A | **UNKNOWN** | **UNKNOWN** — contact IBA licensing |
| **XAUUSD via Twelve Data (vendor OTC spot, not LBMA)** | Yes | N/A | Yes, on Business plan (same terms as PSX row above) | Yes, on Business plan | **No** — separate agreement required | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | Same $149/mo Venture floor as PSX (same vendor relationship) |
| **XAUUSD via MetalCharts/Metals-API/API Ninjas** | Yes (per prior-pass desk research, not re-verified this pass) | Commercial use permitted on some tiers per prior-pass findings | Plausible per prior-pass findings | Plausible | Explicitly **prohibited** on at least one (MetalCharts forbids reselling API access) | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | Low-cost tiers reported in prior pass; **not re-verified this pass** |
| **PKR/USD via State Bank of Pakistan (direct)** | Public PDFs/portal: partial (sign-in needed for API/basket) | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | **UNKNOWN** — SBP's own terms not read this pass |
| **PKR/USD or other FX via OANDA** | API requires a paid licence agreement | Website: "no redistribution… without express written permission" (2021-dated, may be stale) | **UNKNOWN** — requires the current regional API License Agreement, not read this pass | **UNKNOWN** | Explicitly restricted on the website; API-specific terms unread | **UNKNOWN** | **UNKNOWN** | N/A | **UNKNOWN** | Reported "from $4,850/year" (Medium confidence, unverified this pass) |
| **User-uploaded CSV/Parquet** | N/A (not a provider) | Governed by the uploader's own rights attestation, not a vendor licence | Depends entirely on the uploader's attestation being true | Only to the uploading account/workspace, never redistributed by the platform | **Never** redistributed by the platform beyond the uploader's own access | The platform may compute and display derived analytics from it for the uploader | Yes, within the platform's own retention policy | **By definition** — this is the mechanism | The platform does not need to attribute; the uploader attests to their own rights | None — the cost/risk is the uploader's rights claim being false |
| **Synthetic data (platform-generated)** | N/A | Unrestricted — platform-generated | Unrestricted | Unrestricted, **provided it is always labelled `synthetic`** (ADR-003/ADR-008) | Unrestricted (no third-party rights involved) | Unrestricted | Unrestricted | N/A | None | None |

## 2. Markets/providers that must remain disabled in commercial production until permission is verified

Per `docs/DATA_DICTIONARY.md §1` (`availability = pending_licence`):

| Must stay disabled for commercial display | Reason |
|---|---|
| PSX (any adapter) — PSO, HBL, OGDC, MEBL | No signed licence; PSX's own legal notice explicitly prohibits unlicensed commercial/derived-data use |
| XAUUSD via LBMA benchmark | Explicit IBA licence requirement; ADR-008 already excludes it |
| Binance (beyond internal/development use) | Commercial redistribution/display terms are **unconfirmed**, not confirmed-permitted; defaulting to the stricter interpretation per the audit's own instruction not to assume access implies redistribution rights |
| Any FX pair (PKR/USD or otherwise) via any source | No source's commercial terms are confirmed in this pass |
| EODHD (any instrument, until PSX/commercial coverage is confirmed) | Not currently a planned source, but recorded so it is not later assumed to cover PSX by default |

## 3. Development vs. production distinction

- **Development/internal (owner-only, not shown to any external user)**: Binance public klines, synthetic data,
  and user-uploaded CSV are all usable now — none of them require a redistribution licence for a single
  developer's own, non-displayed use, and user-uploaded data is the uploader's own responsibility by
  construction. This matches the MVP data strategy already recommended in
  `docs/market-data/MVP_DATA_SOURCE_DECISION.md`.
- **Production/commercial (any external user, even a single paying subscriber)**: every row above marked
  `UNKNOWN` or "No" for Display/Redistribution must be resolved (a signed licence, a written vendor
  confirmation, or an explicit internal decision to exclude that market) before that market's adapter is set
  to `availability = enabled` for any non-owner account.

## 4. Exact confirmation requests to send to providers (per Task 3's "specify exactly what needs to be
confirmed")

| Provider | Exact question to ask |
|---|---|
| Binance (via their support/legal channel) | "Does Binance's Terms of Use or API terms permit a commercial, subscription-based research platform to display Binance-sourced BTCUSDT/ETHUSDT historical OHLCV to its paying subscribers, and does it permit caching/storing that data server-side? Is there a separate commercial-use or redistribution agreement required?" |
| PSX (marketdatarequest@psx.com.pk) | "What is the cost and process for a commercial-use (not redistribution-to-third-parties) licence covering historical and end-of-day OHLCV for PSO, HBL, OGDC, and MEBL, to be displayed to the subscribers of a paid research platform? Does a derived-data licence (e.g., showing computed returns/volatility rather than raw ticks) carry different terms or cost?" |
| CapitalStake (via their contact form) | "Does your PSX data licence permit you to sub-licence commercial display of PSX EOD/historical data to the end users of a third-party SaaS research platform, and at what cost? What is your data's historical depth and update latency?" |
| Twelve Data (sales) | "Does the Business (Venture) plan's 'subject to exchange licensing' caveat require Monte Carlo QuantLab to obtain anything additional directly from PSX to display Pakistan Stock Exchange data under a Twelve Data Business subscription? What does the 'additional approval for non-US data' process involve and cost?" |
| IBA (IBA-Licensing@ice.com) | "What is the cost and process for a usage licence to reference LBMA Gold Price historical values for research/educational display purposes (not as a priced financial product)?" — **or**: confirm the decision to avoid LBMA entirely (current recommendation) and skip this question. |
| State Bank of Pakistan | "Do SBP's published exchange-rate PDFs/portal data carry any restriction on redistribution or commercial display by a third-party platform?" |
| OANDA (webservices@oanda.com) | "What does the current (2026) API License Agreement permit regarding commercial display of historical FX rates to a subscription platform's end users, and what are current eligibility/country restrictions?" |

## 5. Consistency check against existing risk register

No new risk contradicts `docs/RISK_REGISTER.md`. This matrix **strengthens** R-01 (PSX) and R-02 (vendor
terms) with primary-source evidence rather than resolving them, and **confirms** R-03 (LBMA) is correctly
mitigated by policy (avoid LBMA) rather than by an obtained licence. It adds detail to R-22 (PKR/USD) without
closing it.
