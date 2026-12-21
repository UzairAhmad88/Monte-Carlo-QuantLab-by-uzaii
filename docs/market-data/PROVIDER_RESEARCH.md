# Provider Research — Market Data Feasibility

Phase 0, Step 0.3. Evidence base for `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md` and
`docs/market-data/MVP_DATA_SOURCE_DECISION.md`. This document does not duplicate the desk research already in
`docs/PHASE_0_FEASIBILITY.md §5` — it supersedes it with primary-source verification (direct fetches of
official documentation, not only search-result summaries) and fills gaps that document left open.

**Reading key**: each finding states its **source**, **access date**, **confidence** (High = primary document
read directly and quoted; Medium = primary document summarized by an intermediate tool, or a reputable
secondary source; Low = community/forum claim, unverified), and whether it is a **documented fact** or an
**unresolved interpretation**. Where terms are ambiguous or a question remains open, it is marked
**REQUIRES PROVIDER CONFIRMATION**. No price, permission, or API behavior below is invented; where evidence is
insufficient, that is stated rather than guessed.

---

## A. Cryptocurrency — Binance (BTCUSDT, ETHUSDT)

### A.1 Historical OHLCV / klines access
- **Source**: Binance Spot REST API docs, "Market - Spot REST API" page, Klines/Candlestick section.
  `https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints` — accessed
  2026-12-20. **Confidence: High** (primary documentation, read and quoted directly).
- **Endpoint**: `GET /api/v3/klines` on base `https://api.binance.com`. IP weight: **2**.
- **Parameters**: `symbol` (required), `interval` (required), `startTime`/`endTime` (optional, int64 ms, always
  interpreted in UTC regardless of `timeZone`), `timeZone` (optional, default UTC, accepted range
  `-12:00`…`+14:00`), `limit` (optional, **max 1000, default 500**).
- **Supported intervals (16, verbatim from the page's table)**: `1s`; `1m, 3m, 5m, 15m, 30m`; `1h, 2h, 4h, 6h,
  8h, 12h`; `1d, 3d`; `1w`; `1M`.
- **Behavior**: "If startTime and endTime are not sent, the most recent klines are returned" (quoted).
- **Pagination**: no cursor-based pagination exists for this endpoint (unlike `aggTrades`, which has `fromId`).
  Long history must be paged by repeatedly advancing `startTime` past the last returned candle's close time.
  This stepping method is **not itself documented on the page** — **REQUIRES PROVIDER CONFIRMATION** / testing,
  though it is the standard community approach.
- **Authentication**: the Klines section carries no `(MARKET_DATA)`/`(USER_DATA)` security label, unlike other
  endpoints on the same page that do. This strongly suggests klines is a public, unsigned endpoint, but **the
  page does not say so outright** — documented fact is "no label present"; "therefore no key required" is an
  **interpretation**, high-confidence but not a verbatim guarantee.
- **Historical depth**: **not stated on this page.** Community knowledge (not verified against an official
  source in this research pass) is that spot klines are available from a pair's listing date; this is **marked
  as an unresolved claim, Low confidence**, pending a direct provider confirmation or an empirical check
  (fetching the earliest available candle for BTCUSDT/ETHUSDT).
- A `GET /api/v3/uiKlines` variant exists with the same parameters, "optimized for charts" (same page).

### A.2 Rate limits
- **Source**: `https://developers.binance.com/docs/binance-spot-api-docs/rest-api/limits` — "General REST API
  Information" page (its own URL path is `/en/docs/products/spot/rest-api`), footer dated **"Last modified on
  December 19, 2026"**. Accessed 2026-12-20. **Confidence: High.**
- Limits are **IP-based, not API-key-based**: "The limits on the API are based on the IPs, not the API keys"
  (quoted).
- The actual numeric weight/order caps are **not on this page** — the page points to the `rateLimits` array
  returned by `GET /api/v3/exchangeInfo` (covering `RAW_REQUESTS`, `REQUEST_WEIGHT`, `ORDERS`). **REQUIRES
  PROVIDER CONFIRMATION** (or a direct, non-destructive call to `exchangeInfo`) to get the current numeric
  limits; this research pass did not make that call.
- `429` = rate limit exceeded; `418` = auto-ban for continuing after `429`s, **"from 2 minutes to 3 days"**
  (quoted), with a `Retry-After` header on both.
- **No regional/geographic restriction is stated on this page.** It is widely reported in secondary sources
  that Binance's global site (`binance.com`) restricts U.S. persons, who are directed to the separate
  Binance.US entity with its own terms — this is **not confirmed by the primary docs fetched in this research
  pass** and is recorded as **Low-to-Medium confidence, REQUIRES PROVIDER CONFIRMATION** before any
  jurisdiction-specific deployment decision is made.

### A.3 Terms of use / commercial and redistribution rights
- **Binance Vision dataset terms** (`https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf`): fetched
  successfully as a binary PDF (597,570 bytes), but **its text could not be extracted or decoded** in this
  research pass. **No clause text is confirmed from this document in this pass.** A prior desk-research pass
  (`docs/PHASE_0_FEASIBILITY.md`, 2026-12-20 search-snippet evidence, **Confidence: Medium, secondary**)
  reported that accessing the Datasets implies agreement to these terms, and that the terms restrict using the
  "Binance" or "Binance Vision" name to market a project — **this is carried forward as unverified-by-primary-
  read-in-this-pass**, not newly confirmed. **REQUIRES PROVIDER CONFIRMATION** (e.g., by extracting the PDF
  text locally, or requesting the terms in another format).
- **Binance general Terms of Use** (`https://www.binance.com/en/legal/terms-of-use`,
  `https://www.binance.com/en/terms`): both fetched successfully (HTTP 200) but **returned only site
  navigation/marketing chrome, no actual terms clause text** — the terms appear to render client-side or sit
  at a different path not discovered in this pass. **No clause on market-data redistribution, commercial use,
  caching, or display to third parties was found or confirmed.** **REQUIRES PROVIDER CONFIRMATION** via a
  different retrieval method (e.g., a browser render, or a direct document link from Binance support).
- A Binance developer-forum thread (cited in `docs/PHASE_0_FEASIBILITY.md`, **Confidence: Low**, user-posted,
  not official) stated there was "currently no policy governing specifically the use of public market data
  available via Binance API." This is **not an official statement** and is not relied on as a licensing
  conclusion.

### A.4 Summary disposition for Binance
Binance's **technical** API surface (klines endpoint, intervals, rate-limit mechanics) is **well documented
and verified directly against primary sources** in this pass. Binance's **commercial/redistribution terms are
not confirmed** by any primary document successfully read in this pass — two attempts (the Vision PDF and the
general ToU pages) both failed to yield readable clause text. **This is an open licensing question, not a
closed one**, and is carried into the licensing matrix as `UNKNOWN — REQUIRES PROVIDER CONFIRMATION`, not as a
presumed "yes."

---

## B. Pakistan Stock Exchange (PSO, HBL, OGDC, MEBL)

### B.1 Official data vendors and redistribution
- **Source**: PSX "Data Services & Vending" page, `https://www.psx.com.pk/psx/product-and-services/data-
  services-vending` (the `/services` URL on the same site currently serves identical content). Accessed
  2026-12-20. **Confidence: High** (primary, read and quoted directly, not truncated).
- Local clients are listed with an asterisk meaning **"Authorized to redistribute PSX market data subject to
  PSX's prior approval and license"** (quoted), and this authorization explicitly extends to covering "the
  third party(s) or sub-client(s)" of a redistributing client.
- **Named, currently-authorized local redistribution vendors**: **Capital Stake, Mach42 Pvt. Ltd., Mettis
  Global, ORCA Market Intelligence (SMC-Private) Limited, Sarmaaya Financials.** This is a **documented fact**
  directly from PSX's own page, not a vendor's self-claim.
- **Cross-check**: CapitalStake's own site (`https://www.capitalstake.com/data-solutions`, same access date)
  independently states, under the heading "Authorized Pakistan Stock Exchange Feed vendor": "We are authorized
  data vendors of PSX…" **This self-claim is corroborated by PSX's own vendor list above — two independent
  primary sources agree.** Confidence: **High**.
- **International clients**: PSX refers international clients to Deutsche Börse's vendor list
  (`https://www.mds.deutsche-boerse.com/mds-en/real-time-data/vendorlist`, not fetched in this pass), carried
  forward unchanged from `docs/PHASE_0_FEASIBILITY.md`.
- **No published pricing** was found on any PSX page read in this pass (data-services-vending, services, terms-
  of-use, disclaimer). Confirmed absence, not an oversight: all three pages were read in full or near-full.

### B.2 Legal notice on commercial use
- **Verbatim finding** from the same PSX page: a **"PSX Market Data Legal Notice"** headed "LEGAL NOTICE /
  UNAUTHORIZED USE OF PSX DATA" covers "dissemination, transmission, sale, and commercial use of Market Data
  feed (on a live or delayed basis)" across telecom, electronic channels, print, social media, websites and
  applications, explicitly naming stock prices, bids/asks, volumes, index levels, and PUCARS corporate
  announcements. Use without a PSX-granted right/licence is **"strictly prohibited."** Commercial usage,
  **including internal consumption or third-party sale as derived data**, is "strictly prohibited unless
  acquired with prior approval of PSX" (quoted/paraphrased from the page). PSX reserves the right to pursue
  civil and criminal remedies. Licensing contact: **marketdatarequest@psx.com.pk**. **Confidence: High.**
  This explicitly covers **derived data**, not only raw feeds — a stricter position than this project's
  earlier working assumption, and it is carried into the licensing matrix accordingly.

### B.3 Terms of Use and Disclaimer (website use, distinct from the vending page)
- **Source**: `https://www.psx.com.pk/psx/disclaimer` (read in full) and `https://www.psx.com.pk/psx/terms-of-
  use` (read to ~40,000 of ~55,730 characters verbatim; the remainder was summarized by the fetch tool, **not
  independently verified verbatim** — flagged below). Accessed 2026-12-20. **Confidence: High for the verbatim
  portion, Medium for the summarized remainder.**
- Disclaimer (verbatim fragments): content is provided **"on an 'As is' and 'As Available' basis without
  warranties of any kind"**; PSX disclaims liability "in respect of any material, information, or content
  downloaded or otherwise obtained through the use of the PSX website"; "Reliance upon any content contained in
  or accessed on the PSX website is to be made at your own risk."
  "Copyright 2019 Pakistan Stock Exchange Limited. All rights reserved" — **note the copyright year predates
  the current access date by several years; this is a documented fact about the page's footer, not a claim
  that the page's substantive content is stale**, but it is noted as a freshness caveat.
- Terms of Use (verbatim portion): content is "prepared for informational and/or educational purposes only";
  PSX is broadly defined to include "all its affiliates, partner companies, employees, managers and directors."
- Terms of Use (**summarized, not independently verified verbatim** — treat as Medium confidence pending a
  verbatim re-read): "You may not use the PSX Website or any Content except as expressly provided"; prohibits
  users from selling, licensing, renting, modifying, reproducing, downloading, uploading, transmitting,
  distributing, or disseminating Content, except that a **single, unaltered, personal, non-commercial copy**
  may be printed/downloaded with notices intact; and — directly relevant to the audit's instruction not to
  assume scraping is permissible — a prohibition on using **"spiders, robots, avatars, agents, tools or other
  devices or mechanisms to navigate, search"** the site. The summary also indicates the page refers to separate
  terms for third-party data providers, not published on this page.
- **This directly confirms, independent of the vending-page legal notice, that PSX's own terms of use prohibit
  both commercial redistribution and automated scraping of its website.** Scraping is therefore a documented
  terms-of-use violation, not merely an unreliable engineering strategy.

### B.4 Historical coverage, OHLCV, corporate actions, calendar
- Products listed on the vending page: **Real-Time Data Feed Level 1**, **Level 1+** (adds order book MBO/MBP
  top-10), **Level 2** (adds tick-by-tick), **End-of-Day Data** (open/close/high-low/volume per security),
  **Historical Data** ("historical market data from all past trading sessions," explicitly described as usable
  for "back-testing"), **Corporate Announcements (PUCARS)**. **No specific historical depth (e.g., "20 years")
  or file format is stated on this page** — **REQUIRES PROVIDER CONFIRMATION.**
- Corporate actions: PUCARS (corporate announcements) exists as a data product, but **no adjustment
  methodology or split/dividend-adjusted series is described on the pages read** — **REQUIRES PROVIDER
  CONFIRMATION** (the CapitalStake adapter, §B.5, separately claims a split-adjusted product).
- Trading calendar/sessions: not stated on the pages read in this pass; carried forward from
  `docs/DATA_DICTIONARY.md §2.1` as Asia/Karachi, Monday–Friday, pending direct confirmation of exact session
  hours from PSX itself (CapitalStake's Twelve Data listing, §B.6, gives one specific session-hours string that
  can serve as a secondary cross-check, not a PSX-primary one).

### B.5 CapitalStake (named, PSX-corroborated vendor)
- **Source**: `https://www.capitalstake.com/docs/rest/api/stocks/intro` and
  `https://www.capitalstake.com/data-solutions`, accessed 2026-12-20. **Confidence: High** for what the pages
  state; the pages' own claims about being "authorized" are independently corroborated by PSX (§B.1).
- Products: REST/WebSocket APIs; "Real-time snapshots, intraday time-series, and historical EOD data" (quoted);
  **"End of Day Stocks Adjusted" (split-adjusted) and "End of Day Stocks & Index - Unadjusted"**; 1/5/15-minute
  real-time interval charts; a "Daily Market Summary" product; company financials, corporate
  announcements/payouts (a PUCARS mirror), indices (KSE-100/30, KMI-30, sectoral), ETFs, futures, research
  reports.
- **No published pricing anywhere on either page** — both route to "Contact Us," "Request a Consultation," or
  "Support Portal." An academic/student discount is advertised ("Contact for Discount"). **Category: unpublished
  pricing, contact-sales required.**
- **No redistribution or commercial-use terms are published on either page.** Whether CapitalStake's own
  licence from PSX permits CapitalStake to further sub-licence a commercial research platform like Monte Carlo
  QuantLab, and at what cost, is **entirely unresolved — REQUIRES PROVIDER CONFIRMATION directly with
  CapitalStake.**

### B.6 Twelve Data (PSX coverage)
- **Source**: `https://twelvedata.com/exchanges`, accessed 2026-12-20. **Confidence: High.**
- **PSX is confirmed listed**: row "Pakistan Stock Exchange," MIC code **XKAR**, country Pakistan, delay
  **EOD**, trading hours string **"F, 09:17 - 12:00, 14:15 - 16:30, M-Th, 09:32 - 15:30 (PKT)"** (quoted — this
  is a secondary, vendor-stated session schedule, not a PSX-primary one; it should be cross-checked against
  PSX's own calendar documentation before being relied on for calendar-aware annualisation, per
  `docs/MATHEMATICAL_SPECIFICATION.md §2`). **Minimum individual plan: Pro. Minimum business plan: Venture.**
- **Business plan pricing** (from `https://twelvedata.com/pricing-business`, same access date, **Confidence:
  High**): business plans "are licensed for commercial use, including showing the data to customers, clients,
  users of your app or website or the public, subject to exchange licensing" (quoted). **Venture tier starts
  at $149/month (monthly billing) or $124/month (annual billing)** for the lowest credit tier (610 API / 500 WS
  credits) — this is the **cheapest published figure that would cover a commercially-displayed PSX
  instrument**, since PSX's minimum business plan is Venture. Enterprise starts "from $1,099/month." **No
  published figure exists for Enterprise+ (custom, "Talk to sales" only).**
- **Redistribution is explicitly excluded** from these plans: "Redistribution needs a separate agreement with
  Twelve Data" (quoted). Separately-priced "External distribution" add-ons exist for some named feeds (e.g.,
  ASX from $600/year), but **no external-distribution add-on price is published for PSX specifically** —
  **REQUIRES PROVIDER CONFIRMATION.**
- "Price data for regions outside the United States needs **additional approval** for commercial use" (quoted)
  — this almost certainly applies to PSX (a non-US exchange) but **is not confirmed specifically for PSX** —
  **REQUIRES PROVIDER CONFIRMATION** of what that additional approval entails and costs.
- **No attribution-requirement text was found** on the business pricing page.

### B.7 EODHD (PSX coverage — NOT confirmed)
- **Source**: `https://eodhd.com/pricing` and `https://eodhd.com/financial-apis/terms-conditions`, accessed
  2026-12-20. **Confidence: High for what was read; the PSX-coverage question remains unresolved.**
- **Neither page mentions "Pakistan," "PSX," "Karachi," or ".KAR" anywhere.** A prior desk-research pass
  (`docs/PHASE_0_FEASIBILITY.md`) found a `PSX.KAR` ticker page on EODHD's site via search, but **this pass's
  direct reads of the pricing and terms pages do not confirm that coverage is included in any named, published
  plan.** **Disposition: REQUIRES PROVIDER CONFIRMATION** — do not assume EODHD covers PSX commercially until
  confirmed.
- Published monthly prices (USD, verbatim from the pricing page): Free $0; "Historian" (EOD Historical
  All-World) **$19.99/mo** ($16.58/mo annual); "Active trader" (EOD + Intraday) **$29.99/mo**; "Equity analyst"
  (Fundamentals) **$59.99/mo**; "Best Offer" (ALL-IN-ONE) **$99.99/mo**.
- Terms of Conditions, "Personal and Commercial Use of Information" section (verbatim/near-verbatim): draws a
  **Non-Professional User vs. Professional User** distinction. Non-Professional Users may "store, manipulate,
  and analyze the data for private, non-commercial purposes" but are explicitly prohibited from **"Selling,
  reselling, retransmitting, redistributing, displaying, or granting access to the Information or Services,
  whether in its original or repackaged form."** A business use (Monte Carlo QuantLab's intended commercial use)
  would make the project a **Professional User**, for which **no published licence terms exist on this page**
  — routed to sales. A separate "Commercial / B2B Plans" page exists (`https://eodhd.com/commercial-pricing`,
  not fetched) — **REQUIRES PROVIDER CONFIRMATION.**

### B.8 PSX disposition
PSX's **own primary sources are unusually clear and strict**: redistribution and even derived-data commercial
use require a PSX-granted licence (contact: marketdatarequest@psx.com.pk); automated scraping is explicitly
against its Terms of Use; a short, named list of authorized local vendors exists and is independently
corroborated (CapitalStake). Third-party aggregator coverage is **confirmed for Twelve Data** (with a real,
published Venture-tier price floor of $149/month) but **unconfirmed for EODHD**.

---

## C. XAUUSD (gold)

### C.1 LBMA Gold Price — benchmark, not a continuous feed
- **Source**: `https://www.lbma.org.uk/prices-and-data/lbma-gold-price` and `…/lbma-gold-price-disclaimer`,
  accessed 2026-12-20 (page footer: "© 2026 LBMA"). **Confidence: High** (primary, read directly).
- **Administrator**: "The LBMA Gold Price is administered independently by ICE Benchmark Administration (IBA)"
  (quoted); IBA "provides the auction platform on which the LBMA Gold Price is calculated," with LBMA holding
  the underlying intellectual-property rights (the two pages phrase ownership slightly differently — noted as
  a minor internal inconsistency on LBMA's own site, not a project error).
- **Licence requirement (verbatim)**: **"Any party using the LBMA Gold Price for valuation and pricing
  activities and in transactions and financial products requires a usage licence with IBA."** This directly
  confirms and strengthens the prior finding in `docs/PHASE_0_FEASIBILITY.md` and the posture already adopted
  in ADR-008 (do not use the LBMA price without an IBA licence).
- **Fixing vs. continuous feed**: neither page uses the word "fixing" explicitly, but both describe an
  **auction** process ("IBA independently administers the price and provides the auction platform…," "fifteen
  direct participants… contribute to the LBMA Gold Price"), consistent with the prior understanding that this
  is a periodic benchmark auction, not a continuously updating spot tick feed. **This is the research team's
  interpretation of the auction-process language, not a verbatim "this is not real-time" statement** — flagged
  accordingly, Confidence: Medium-High.
- **Historical access**: a Member login portal exists (`portal.lbma.org.uk`); the specific "tables moved to a
  Members' Portal, access based on self-certification" finding is **carried forward from the prior desk-
  research pass** (`docs/PHASE_0_FEASIBILITY.md`, citing `https://www.lbma.org.uk/articles/lbma-benchmark-
  prices-data-tables-are-moving`, dated November 2025) and **was not independently re-verified by a fresh fetch
  of that specific article in this pass** — Confidence: Medium (secondary/prior-pass).

### C.2 Vendor OTC spot alternatives (not the LBMA benchmark)
Carried forward from `docs/PHASE_0_FEASIBILITY.md` (desk research, **Confidence: Medium**, not re-fetched
directly in this pass, since the LBMA-avoidance decision does not depend on re-verifying them): **Twelve Data**
commodities (same business-plan terms and $149/month Venture floor as §B.6, since it is the same vendor and
plan structure); **MetalCharts** (claims commercial use permitted on every tier, free included, but forbids
reselling API access itself); **Metals-API** (historical back to 1999-01-04, commercial terms unconfirmed);
**API Ninjas** (commercial use requires a paid tier). **None of these distinguishes itself as an official
exchange-traded futures settlement price** — all are vendor-aggregated OTC/indicative spot, which is the
correct category for a "XAUUSD" research instrument (distinct from COMEX gold futures, which would need a
separate, not-yet-researched exchange-data licence).

### C.3 Currency convention
XAUUSD is quoted as US dollars per troy ounce of gold (base currency XAU, quote currency USD) — a standard
market convention, not something requiring provider confirmation.

### C.4 XAUUSD disposition
The benchmark (LBMA/IBA) is **confirmed blocked** without a specific IBA licence, independent of this
project's general commercial plans — ADR-008's existing policy is reaffirmed, not merely assumed. A vendor OTC
spot series (Twelve Data, business tier) is the practical, licensable path, at the same $149/month floor as
PSX via the same vendor — a potential efficiency (one vendor relationship could cover both XAUUSD and PSX,
**pending confirmation that Twelve Data's PSX coverage's "additional approval for non-US data" is actually
obtainable and at what cost**, §B.6).

---

## D. FX (including PKR/USD)

### D.1 PKR/USD — no confirmed free official API
- **Source**: WebSearch of State Bank of Pakistan (SBP) official channels, accessed 2026-12-20.
  **Confidence: Medium** (search-result synthesis, not a direct primary fetch of SBP's own terms in this pass).
- SBP publishes **daily exchange-rate PDFs** at deterministic URLs (e.g., `sbp.org.pk/ecodata/rates/war/…`,
  `BFER_Daily.pdf`) and operates a data portal (`easydata.sbp.org.pk`) where datasets can be viewed/downloaded
  without sign-in, but **API access and a "data basket" require sign-in** — exact API terms **not read in this
  pass — REQUIRES PROVIDER CONFIRMATION**, including whether SBP's own terms permit programmatic ingestion of
  its published PDFs/portal data into a commercial product.
- Third-party wrappers exist over the same SBP-published numbers: **Frankfurter** (`api.frankfurter.dev`) lists
  SBP as a source with PKR coverage from 2013; **AllRatesToday** offers a JSON API (free for latest rate only;
  historical dates require a paid plan). Neither was fetched directly in this pass; both are **secondary,
  Confidence: Medium**, and neither resolves the underlying question of what SBP's own terms permit a
  downstream commercial redistributor to do.
- **Disposition**: PKR/USD remains the **least-resolved data dependency** in this research pass, consistent
  with Risk R-22 in `docs/RISK_REGISTER.md`. **REQUIRES PROVIDER CONFIRMATION directly with SBP**, or a
  decision to source PKR/USD from a commercial FX vendor (e.g., Twelve Data, OANDA) instead of the central bank
  directly.

### D.2 OANDA (general FX candidate, not PKR-specific)
- **Source**: WebSearch of OANDA's published legal/API documents, accessed 2026-12-20. **Confidence: Medium**
  (search-result synthesis of document titles and dated PDFs; the operative clauses of the current API Licence
  Agreement were **not read directly** in this pass).
- **Redistribution restricted**: OANDA's (2021-dated) Terms of Use state users may not "redistribute, copy,
  amend, or commercially exploit any materials found on the Web Site or the Tools without OANDA's express
  written permission" (quoted from the search summary, **document date 2021 — may not reflect current terms**,
  flagged as a freshness caveat).
- **Separate, regional API License Agreements exist** (US, Canada, Australia, Europe variants found, dated
  2021–2023), defining "Licensed Materials" to include the API, rate feed, rates, and prices — **their specific
  redistribution/permitted-use clauses were not retrieved in this pass — REQUIRES PROVIDER CONFIRMATION.**
- **Historical depth**: rates back to 1990 (search-result claim, Medium confidence).
- **Pricing**: "API plans start from $4,850 per year" (search-result claim, **Medium confidence, not a direct
  primary-page fetch in this pass**, and the underlying document dates found (2021–2023) suggest this figure
  should be reconfirmed directly before any commitment).
- **Country/eligibility restrictions**: **not found in this pass — REQUIRES PROVIDER CONFIRMATION.**

### D.3 FX disposition
No FX pair (including PKR/USD, and any future EURUSD/XAGUSD extension) has a confirmed, low-cost, clearly-
licensed commercial source as of this research pass. This is recorded as an **open dependency**, not resolved
here, consistent with the "future extension" positioning of FX in ADR-006 and `docs/PROJECT_BLUEPRINT.md`.

---

## E. CSV and user-uploaded data

No external provider research applies here by definition — see `docs/market-data/CANONICAL_DATA_MODEL.md §4`
for the provider-independent import strategy (CSV/Parquet, multi-instrument/currency/frequency, validation and
metadata requirements), which is a design specification, not a research finding.

## F. Synthetic data

No external provider research applies here — see `docs/market-data/CANONICAL_DATA_MODEL.md §5` for the
controlled synthetic-data capability specification (GBM, normal/lognormal, correlated assets, controlled
volatility, missing observations, outliers, stress scenarios), building directly on
`docs/MATHEMATICAL_SPECIFICATION.md §3` (already-specified stochastic process conventions) rather than
duplicating it.

---

## Bibliography (sources used in this document)

| # | Organization | Title/page | URL | Accessed | Confidence | Fact or interpretation |
|---|---|---|---|---|---|---|
| 1 | Binance | Market - Spot REST API (Klines) | https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints | 2026-12-20 | High | Fact (verbatim) |
| 2 | Binance | General REST API Information (Limits) | https://developers.binance.com/docs/binance-spot-api-docs/rest-api/limits | 2026-12-20 | High | Fact (verbatim); numeric weight caps unresolved |
| 3 | Binance | Vision Dataset Terms of Use (PDF) | https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf | 2026-12-20 | Low (text extraction failed) | Unresolved |
| 4 | Binance | Terms of Use | https://www.binance.com/en/legal/terms-of-use , https://www.binance.com/en/terms | 2026-12-20 | Low (no clause text found) | Unresolved |
| 5 | PSX | Data Services & Vending | https://www.psx.com.pk/psx/product-and-services/data-services-vending | 2026-12-20 | High | Fact (verbatim) |
| 6 | PSX | Terms of Use | https://www.psx.com.pk/psx/terms-of-use | 2026-12-20 | High (partial verbatim) / Medium (remainder) | Fact |
| 7 | PSX | Disclaimer | https://www.psx.com.pk/psx/disclaimer | 2026-12-20 | High | Fact (verbatim) |
| 8 | CapitalStake | API docs intro; Data Solutions | https://www.capitalstake.com/docs/rest/api/stocks/intro , https://www.capitalstake.com/data-solutions | 2026-12-20 | High | Fact (self-claim, corroborated by #5) |
| 9 | Twelve Data | Exchanges list | https://twelvedata.com/exchanges | 2026-12-20 | High | Fact (verbatim) |
| 10 | Twelve Data | Business pricing | https://twelvedata.com/pricing-business | 2026-12-20 | High | Fact (verbatim) |
| 11 | EODHD | Pricing | https://eodhd.com/pricing | 2026-12-20 | High | Fact (verbatim); PSX coverage not confirmed |
| 12 | EODHD | Terms & Conditions | https://eodhd.com/financial-apis/terms-conditions | 2026-12-20 | High | Fact (verbatim/near-verbatim) |
| 13 | LBMA | LBMA Gold Price | https://www.lbma.org.uk/prices-and-data/lbma-gold-price | 2026-12-20 | High | Fact (verbatim) |
| 14 | LBMA | Gold Price Disclaimer | https://www.lbma.org.uk/prices-and-data/lbma-gold-price/lbma-gold-price-disclaimer | 2026-12-20 | High | Fact (verbatim) |
| 15 | LBMA | Benchmark tables moving (prior pass) | https://www.lbma.org.uk/articles/lbma-benchmark-prices-data-tables-are-moving | 2026-12-20 (prior pass) | Medium | Fact, not re-verified this pass |
| 16 | State Bank of Pakistan (via search synthesis) | Exchange rate portal/PDFs | https://easydata.sbp.org.pk/ , https://www.sbp.org.pk/ecodata/BFER_Daily.pdf | 2026-12-20 | Medium | Fact, terms unresolved |
| 17 | Frankfurter / AllRatesToday (secondary) | SBP data wrappers | https://frankfurter.dev/providers/sbp/ , https://allratestoday.com/blog/sbp-exchange-rate-api/ | 2026-12-20 | Medium | Fact (secondary) |
| 18 | OANDA (via search synthesis) | Terms of Use, API License Agreements | https://legal.oanda.com/oc/api_license_agreement_oc/en , https://www.oanda.com/assets/documents/425/OANDA_Terms_of_Use_Agreement.pdf | 2026-12-20 | Medium | Fact (secondary); current clauses unread |
| 19 | (prior pass, carried forward) | MetalCharts, Metals-API, API Ninjas | https://metalcharts.org/api-terms , https://metals-api.com/symbols/XAU , https://api-ninjas.com/api/goldprice | 2026-12-20 (prior pass) | Medium | Fact, not re-verified this pass |
