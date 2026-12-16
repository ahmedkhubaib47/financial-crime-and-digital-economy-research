# Public Data Sources and Provenance

All external data accessed **2026-12-15**. Raw API payloads are cached
verbatim under `data/raw/` (git-ignored; regenerate with
`python scripts/download_public_data.py`, which also writes a manifest
with URLs and access dates). Derived tidy tables are committed under
`data/sample/` so results can be inspected without re-downloading.

## Bitcoin fee market

| Series | Source | URL |
|---|---|---|
| Total transaction fees (BTC/day) | Blockchain.info Charts API | https://api.blockchain.info/charts/transaction-fees?timespan=5years&format=json |
| Confirmed transactions/day | Blockchain.info Charts API | https://api.blockchain.info/charts/n-transactions?timespan=5years&format=json |
| Market price (USD/BTC) | Blockchain.info Charts API | https://api.blockchain.info/charts/market-price?timespan=5years&format=json |
| Mempool size (bytes, congestion proxy) | Blockchain.info Charts API | https://api.blockchain.info/charts/mempool-size?timespan=5years&format=json |
| Fee-rate percentiles (sat/vB, cross-check) | mempool.space API | https://mempool.space/api/v1/mining/blocks/fee-rates/3y |

Notes:

- The Blockchain.info charts endpoint intermittently returns HTTP
  502/503; the downloader retries with backoff. The
  `fees-usd-per-transaction` chart returned 404 and is not used; mean
  fee per transaction is derived as
  `total_fees_btc × price_usd / transactions` and labeled a mean (the
  API does not publish a median fee).
- Mempool size at the 5-year window is sampled roughly every 1.2 days
  (1,502 of 1,816 panel days have an observation); observations are
  averaged within UTC dates. No interpolation is performed.
- Panel coverage as downloaded: 2021-12-16 to 2026-12-08 (the API's
  latest complete days at access time).

## FBI IC3 cryptocurrency fraud

Figures are transcribed from the primary report PDFs only; the cited
table (`data/sample/ic3_crypto_aggregates.csv`, generated from
`src/fincrime_research/ic3.py`) carries source, URL, access date and a
precision flag per row.

| Report | URL |
|---|---|
| 2022 Internet Crime Report | https://www.ic3.gov/AnnualReport/Reports/2022_IC3Report.pdf |
| 2023 Internet Crime Report | https://www.ic3.gov/AnnualReport/Reports/2023_IC3Report.pdf |
| 2023 Cryptocurrency Fraud Report | https://www.ic3.gov/AnnualReport/Reports/2023_IC3CryptocurrencyReport.pdf |
| 2024 Annual Report | https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf |
| 2025 Annual Report | https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf |

Definitional note: 2022–2023 split cryptocurrency involvement across
"Cryptocurrency" and "Cryptocurrency Wallet" descriptors (summed here;
the 2023 sum reproduces the published 69,468 complaints and the
published 45% loss increase over 2022). From 2024 a single
"Cryptocurrency" descriptor is used. IC3 data are victim-reported and
understate true incidence.

## World Bank digital adoption

World Bank API v2, countries PAK/IND/BGD, 2000–2026, accessed
2026-12-15 (API vintage `lastupdated` 2026-11-11):

| Indicator | URL |
|---|---|
| IT.NET.USER.ZS — internet use (% population) | https://api.worldbank.org/v2/country/PAK;IND;BGD/indicator/IT.NET.USER.ZS?format=json&per_page=500&date=2000:2026 |
| FX.OWN.TOTL.ZS — account ownership (% ages 15+, Findex) | https://api.worldbank.org/v2/country/PAK;IND;BGD/indicator/FX.OWN.TOTL.ZS?format=json&per_page=500&date=2000:2026 |
| IT.CEL.SETS.P2 — mobile subscriptions (per 100 people) | https://api.worldbank.org/v2/country/PAK;IND;BGD/indicator/IT.CEL.SETS.P2?format=json&per_page=500&date=2000:2026 |
| IT.NET.SECR.P6 — secure Internet servers (per 1m people) | https://api.worldbank.org/v2/country/PAK;IND;BGD/indicator/IT.NET.SECR.P6?format=json&per_page=500&date=2000:2026 |

Notes: Pakistan internet use has no 2021–2023 observations in this
vintage and jumps from 18.9% (2020) to 57.3% (2024) — treated as a
likely source/methodology break, shown with a gap in figures, never
interpolated. Account ownership exists only for Global Findex survey
years (2011, 2014, 2017, 2021, 2024).

## Synthetic data

The survey toolkit demonstration and the original blockchain-cost
demonstration (`scripts/run_demonstration.py`) use clearly labeled
synthetic data generated in-repo. They are method checks, not
empirical findings, and are kept separate from every public-data
result. If the Bitcoin download/cache is unavailable,
`run_public_data_analysis.py` falls back to that synthetic series and
labels the affected output "SIMULATED".
