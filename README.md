# Financial Crime and Digital Economy Research

Ahmed Khubaib — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS

## Abstract

This repository combines a cited public-data analysis program with a
clearly labeled synthetic survey toolkit, extending undergraduate
research at LUMS whose original materials are still being recovered
(research in progress; nothing here is peer-reviewed). On real public
data: the median daily mean Bitcoin transaction fee was USD 1.34
over 1,816 days (2021-12-16 to 2026-12-08) with a heavy right tail
(99th percentile USD 22.52); FBI IC3 reported cryptocurrency-fraud
losses rose from USD 3.85 billion (2022) to USD 11.37 billion (2025),
with a 2024 descriptor change that limits comparability; and World
Bank indicators show Pakistan's account ownership at 27.3% of adults
in 2024, far below India (89.0%) and Bangladesh (43.3%), while
internet use reached 57.3% in 2024 after a likely methodology break.
Survey-toolkit numbers are synthetic method checks only, never the
original survey's findings.

## Research question and contribution

**Questions.** How do Bitcoin transaction fees behave under network
congestion? How large and concentrated is reported
cryptocurrency fraud in IC3 data? And how does Pakistan's digital
adoption compare with regional peers as exposure context for
digital-fraud risk?

**Contribution.** A validated public-data pipeline with per-figure
provenance (source, URL, access date), descriptive fee-congestion
inference using Newey–West HAC errors and block bootstrap with
explicit non-causal reading, IC3 aggregates transcribed from primary
report PDFs with descriptor-change reconciliation, World Bank
comparisons that show gaps instead of interpolating them, and a
tested survey toolkit (cleaning, reliability, association,
anonymization) demonstrated only on labeled synthetic data while
recovery continues.

## Data

- **Bitcoin fees (real):** Blockchain.info Charts API aggregates and
  mempool.space fee-rate percentiles, accessed 2026-12-15; raw
  payloads are cached in git-ignored `data/raw/` with a provenance
  manifest and are not redistributed here. Endpoints are listed in
  [`docs/public_data_sources.md`](docs/public_data_sources.md).
- **Cryptocurrency fraud (reported):** FBI IC3 annual and
  cryptocurrency-fraud report PDFs, 2022–2025, transcribed into the
  committed cited table `data/sample/ic3_crypto_aggregates.csv`
  with per-row source, URL, access date, and precision. Figures are
  victim-reported and understate true incidence.
- **Digital adoption (real):** World Bank API v2 indicators
  IT.NET.USER.ZS, FX.OWN.TOTL.ZS, IT.CEL.SETS.P2, and
  IT.NET.SECR.P6 for Pakistan, India, and Bangladesh, accessed
  2026-12-15 (API vintage last updated 2026-11-11); tidy tables are
  committed under `data/sample/`.
- **Survey toolkit (synthetic):** documented in-repository generator
  (400 synthetic respondents, seed 7); no participant-level personal
  information is published, and the original survey remains
  unrecovered (see `docs/recovery_log.md`).
- **Access and reuse:** all external sources are public and cited at
  the URLs in `docs/public_data_sources.md`; cite the original
  Blockchain.info, mempool.space, FBI IC3, and World Bank sources
  for reused figures. No reuse license for those sources is claimed
  by this repository.

Undergraduate research recovery (Lahore University of Management
Sciences) on financial crime and the digital economy, extended with a
public-data analysis program. The repository has two clearly
separated parts:

1. **Public-data analysis (real data, cited)** — Bitcoin transaction
   fees and congestion, FBI IC3 cryptocurrency-fraud aggregates, and
   World Bank digital-adoption indicators for Pakistan. Every external
   figure is cited with source, URL and access date
   (`docs/public_data_sources.md`).
2. **Survey toolkit (synthetic demonstration only)** — questionnaire,
   cleaning, reliability, association and anonymization tools
   demonstrated on clearly labeled synthetic data while the original
   survey materials are being recovered. Synthetic results are method
   checks, never the original survey's findings.

Original research materials are still being recovered; see
`docs/recovery_log.md` for status. Nothing here is described as
peer-reviewed, and no participant-level personal information is
published.

## Repository Layout

```
src/fincrime_research/
  public_data.py       downloaders/parsers: Blockchain.info, mempool.space,
                       World Bank (cached raw payloads, validated)
  fee_market.py        Bitcoin daily panel, fee levels/regimes/spikes,
                       log-log elasticity (OLS + Newey-West HAC +
                       block bootstrap)
  ic3.py               FBI IC3 crypto-fraud aggregates transcribed from
                       primary report PDFs, with per-row citations
  digital_adoption.py  World Bank tidy table, Pakistan trends/comparators
  questionnaire.py     survey schema contract (template, recovery pending)
  cleaning.py          validation, reverse coding, scale scoring
  reliability.py       Cronbach's alpha, item diagnostics
  association.py       chi-square/Cramer's V, logistic regression + ORs
  anonymization.py     identifier removal, generalization, k-anonymity
  survey_generator.py  documented synthetic survey generator
  blockchain_costs.py  synthetic fee series (labeled method check)
scripts/
  download_public_data.py      fetch/cache public data into data/raw/
  run_public_data_analysis.py  real-data analysis -> results/ + figures
  run_demonstration.py         synthetic toolkit demonstration
data/sample/           committed tidy tables (IC3 cited table, World Bank,
                       derived Bitcoin daily panel)
data/raw/              raw API cache (git-ignored, regenerable)
docs/                  methodology notes, source register, recovery log
tests/                 27 unit tests (no network required)
results/               summaries (JSON + Markdown) and figures
```

## Reproducibility

Environment: Python with [`requirements.txt`](requirements.txt)
(NumPy, pandas, SciPy, scikit-learn, Matplotlib). Public-data results
are tied to the 2026-12-15 access vintage; the analysis runs offline
from the raw cache, and any synthetic fallback is labeled
**SIMULATED** in its output. Fixed seeds: synthetic survey 7,
synthetic fee series 11, block bootstrap 20261215.


```bash
pip install -r requirements.txt
python scripts/download_public_data.py        # cache public data (data/raw/)
python scripts/run_public_data_analysis.py    # real-data results + figures
python scripts/run_demonstration.py           # synthetic toolkit demo
python -m unittest discover -s tests          # 27 tests
```

`run_public_data_analysis.py` works offline from the cache; if the
Bitcoin cache is missing and downloading fails, that section falls
back to the synthetic series and labels its output **SIMULATED**.

---

## Results I — Bitcoin Transaction Fees (Real Public Data)

Daily panel, 2021-12-16 to 2026-12-08 (1,816 days), from
Blockchain.info chart aggregates (total fees, confirmed transactions,
market price, mempool size; accessed 2026-12-15). Mean fee per
transaction = total fees (BTC) × price (USD) / transactions — a mean,
labeled as such, because the API publishes no median fee.
mempool.space fee-rate percentiles provide an independent cross-check.

![Bitcoin mean fee per transaction](results/btc_fee_per_tx.svg)

- **Levels.** Median daily mean fee **USD 1.34**, mean USD 2.55, 90th
  percentile USD 5.25, 99th percentile USD 22.52, maximum USD 127.21
  on 2024-04-20. Fees exceeded USD 5 on 10.2% of days and USD 10 on
  4.5% of days — a low typical cost with a heavy right tail.
- **Regimes.** Yearly median fee: USD 1.41 (2022), 2.15 (2023), 3.19
  (2024), 1.17 (2025), 0.34 (2026 to Dec 8). Daily log-fee volatility
  (SD of daily log changes) rose from 0.17 in 2022 to 0.44 in 2024,
  and remained elevated (0.30 in 2025, 0.34 in 2026) even as the level
  collapsed — fee *unpredictability* persisted after fee *levels*
  fell.
- **Spike episodes.** Four distinct episodes above the 95th-percentile
  threshold (USD 8.98): May 2023 (peak USD 31.44), Nov 2023–Mar 2024
  (119 calendar days, peak USD 37.66), Apr–May 2024 (peak USD 127.21),
  and a two-day June 2024 spike (peak USD 83.81). High-fee regimes are
  episodic, not the norm.
- **Cross-check.** Over 1,086 overlapping days, mempool.space's median
  fee rate was 2.5 sat/vB and correlated with the derived fee per
  transaction at Spearman ρ = 0.924, supporting the derived series.

### Fee elasticity (descriptive, not causal)

Log-log OLS with Newey–West HAC standard errors and circular
block-bootstrap 95% CIs. Fees and congestion are jointly determined in
the fee auction and both respond to demand shocks and the BTC price,
so these slopes are descriptive associations, **not causal
elasticities**.

| Specification | Slope | HAC SE | Bootstrap 95% CI | R² | n |
|---|---:|---:|---|---:|---:|
| log fee/tx (USD) on log mempool size, levels | 0.242 | 0.024 | 0.177 to 0.303 | 0.293 | 1,502 |
| log fee/tx (BTC) on log mempool size, levels | 0.263 | 0.031 | 0.175 to 0.340 | 0.217 | 1,502 |
| log median fee rate (sat/vB) on log mempool, levels | 0.389 | 0.030 | 0.300 to 0.465 | 0.484 | 898 |
| Δlog fee/tx on Δlog mempool size, daily | 0.054 | 0.008 | 0.038 to 0.069 | 0.036 | 1,501 |
| log fee/tx on log transactions/day, levels | −0.622 | 0.157 | −0.998 to −0.218 | 0.050 | 1,816 |
| Δlog fee/tx on Δlog transactions/day, daily | −0.754 | 0.075 | −0.900 to −0.592 | 0.164 | 1,815 |

![Fees vs congestion](results/fee_vs_congestion_real.svg)

Reading: congestion (mempool backlog) is positively associated with
fees, most strongly for the fee *rate* (sat/vB) and in levels across
regimes; day-to-day co-movement is much weaker (0.054). Raw
transaction counts are negatively associated with fees — with
near-fixed block capacity, high fees price out small transactions and
counts vary with batching/composition, so counts are a poor congestion
proxy. This contrasts with the synthetic demonstration's built-in
elasticity of 1.35 (Section IV), which the toolkit recovers by
construction; real descriptive elasticities are far smaller.

## Results II — FBI IC3 Cryptocurrency Fraud (Reported)

Transcribed from primary IC3 report PDFs (2022–2025 annual reports and
the 2023 Cryptocurrency Fraud Report; accessed 2026-12-15). Full cited
table: `data/sample/ic3_crypto_aggregates.csv`. IC3 figures are
victim-reported complaints and self-reported losses — they understate
true incidence and reflect reporting propensity as well as fraud.

| Year | Crypto complaints | Reported losses | Avg loss/complaint | Investment share of losses | Crypto share of all complaints |
|---|---:|---:|---:|---:|---:|
| 2022 | 52,091 | USD 3.85bn | USD 73,819 | 66.8% | 6.5% |
| 2023 | 69,468 | USD 5.59bn | USD 80,433 | 70.9% | 7.9% |
| 2024 | 149,686 | USD 9.32bn | USD 62,279 | 62.4% | 17.4% |
| 2025 | 181,565 | USD 11.37bn | USD 62,604 | 64.0% | 18.0% |

![IC3 crypto trend](results/ic3_crypto_trend.svg)

- Reported crypto losses grew at a 43.5% CAGR over 2022–2025
  (2.96× in three years); complaints at 51.6% CAGR. Investment fraud
  with a crypto nexus is consistently the dominant loss category
  (62–71% of crypto losses; USD 7.28bn in 2025).
- Crypto complaints rose from 6.5% to 18.0% of all IC3 complaints, and
  crypto losses are roughly half of all reported IC3 losses in
  2024–2025 (approximate; annual totals are published rounded).
- **Measurement caveat.** 2022–2023 split crypto involvement across
  "Cryptocurrency" and "Cryptocurrency Wallet" descriptors (summed
  here; the 2023 sum reproduces the published 69,468 complaints and
  45% loss increase exactly); from 2024 a single descriptor is used.
  The 2023→2024 complaint doubling therefore partly reflects
  reporting/classification change — note average loss per complaint
  *fell* as counts jumped — and should not be read as pure incidence
  growth. Loss growth (+66% in 2024, +22% in 2025, as published) is
  the more comparable series.

## Results III — Pakistan Digital Adoption (World Bank)

World Bank API v2 (accessed 2026-12-15; vintage last updated
2026-11-11), Pakistan with India/Bangladesh comparators. Descriptive
exposure context only: no causal link to fraud incidence is estimated,
and US-reported IC3 data are not merged with Pakistan aggregates.

![Pakistan digital adoption](results/pakistan_digital_adoption.svg)

- **Internet use:** Pakistan 57.3% of population in 2024 (India 70.0%
  in 2025, Bangladesh 53.4% in 2024). Pakistan's series has no
  2021–2023 observations in this vintage and jumps from 18.9% (2020)
  to 57.3% (2024) — treated as a likely source/methodology break,
  shown as a gap, never interpolated.
- **Account ownership (Global Findex, ages 15+):** Pakistan rose from
  10.3% (2011) to 27.3% (2024) across five survey waves, but remains
  far below Bangladesh (43.3%) and India (89.0%) in 2024 — a large
  population is coming online faster than it is being banked, the
  exposure profile most relevant to digital-fraud risk.
- **Mobile subscriptions:** 76.9 per 100 people in Pakistan (2024),
  vs 79.4 in India and 108.1 in Bangladesh (values above 100 reflect
  multiple SIMs, not unique users).
- **Secure Internet servers:** 109.7 per million people in Pakistan
  (2024), vs 527.1 in Bangladesh and 1,212.4 in India — the thinnest
  secure-infrastructure base of the three.

## Results IV — Survey Toolkit (Synthetic Demonstration Only)

> All numbers in this section come from labeled synthetic data
> generated to exercise the toolkit. They are method checks — the
> generator's built-in effects being recovered — not empirical
> findings, not the original undergraduate survey, and not evidence
> about any real population. The original survey remains unrecovered
> (see `docs/recovery_log.md`); its previously discussed ~200
> participants are unverified and not stated as fact.

- Survey demonstration (400 synthetic respondents): Cronbach's alpha
  0.804 (digital financial literacy) and 0.842 (trust in digital
  finance); logistic odds ratio for scam loss per +1 SD literacy 0.47
  (95% CI 0.34–0.64), recovering the generator's protective effect.
- Synthetic blockchain-cost demonstration (730 synthetic days):
  log-log fee elasticity vs congestion 1.35 (SE 0.022), R² = 0.842 —
  the built-in parameter, included to validate the estimator before
  the real-data analysis in Section I.

Full output: `results/demonstration_summary.md` / `.json`.

## Methods

- **Downloads and caching.** `public_data.py` fetches public API
  endpoints with an identifying user agent, retries transient HTTP
  502/503 responses with backoff, validates payload structure (an HTML
  error page raises instead of parsing as data), and caches raw
  JSON under `data/raw/` with a provenance manifest.
- **Inference.** Daily fee series are autocorrelated and
  heteroskedastic (residual lag-1 autocorrelation ≈ 0.9 in levels), so
  elasticity regressions use Newey–West HAC standard errors plus a
  circular block bootstrap (14-day blocks, 1,000 reps), and report a
  first-difference specification alongside levels. The estimator is
  tested for recovery of a known elasticity under AR(1) errors.
- **Validation.** Parsers are unit-tested on API-shaped fixtures;
  IC3 descriptor sums are tested against published headlines
  (69,468 complaints in 2023; +45%/+66% loss growth; USD 62,604
  average loss in 2025 — all reproduced from the transcribed table).
- **No interpolation, no silent gaps.** Missing World Bank years and
  unsampled mempool days stay missing and are counted in the outputs.

## Limitations

- Mean (not median) fee per transaction; daily aggregates hide
  intraday fee dynamics and transaction-size composition.
- Elasticity estimates are descriptive associations with endogeneity
  (joint determination, price effects, regime shifts such as
  inscription-driven demand); no causal interpretation is supported.
- IC3 data are US-centric, victim-reported, and subject to the 2024
  descriptor change; they do not measure Pakistan-specific fraud.
- Pakistan internet-use series has a likely methodology break
  (2020→2024); Findex account ownership is survey-wave only.
- The questionnaire schema is a reconstruction template, not the
  recovered original instrument; survey associations in the synthetic
  demonstration are not causal estimates and not findings.
- Public APIs revise history; results are tied to the 2026-12-15
  access vintage recorded in `docs/public_data_sources.md`.

## Status

Public-data program complete and tested (27 tests passing).
Undergraduate materials recovery in progress: original questionnaire,
dataset and drafts not yet recovered; whether the research areas were
separate projects is being verified before they are combined or split.

## References

- Federal Bureau of Investigation, Internet Crime Complaint Center.
  *Internet Crime Reports*, 2022–2025, and *Cryptocurrency Fraud
  Report* (2023). https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf
  (full register in [`docs/public_data_sources.md`](docs/public_data_sources.md)).
- World Bank. *World Development Indicators* and *Global Findex*
  indicators IT.NET.USER.ZS, FX.OWN.TOTL.ZS, IT.CEL.SETS.P2,
  IT.NET.SECR.P6, via API v2. https://api.worldbank.org/v2/country/PAK;IND;BGD/indicator/IT.NET.USER.ZS?format=json&per_page=500&date=2000:2026
- Blockchain.info. *Charts API* (transaction fees, transactions,
  market price, mempool size). https://api.blockchain.info/charts/transaction-fees?timespan=5years&format=json
- mempool.space. *Mining fee-rates API* (fee-rate percentiles).
  https://mempool.space/api/v1/mining/blocks/fee-rates/3y

## Citation

If you use this work, please cite it using the metadata in
[`CITATION.cff`](CITATION.cff):

> Khubaib, A. (2026). *Financial Crime and Digital Economy Research* (Version 0.1.0) [Software].
> https://github.com/ahmedkhubaib47/financial-crime-and-digital-economy-research

```bibtex
@software{khubaib_2026_financial_crime_and_digital_economy_research,
  author  = {Khubaib, Ahmed},
  title   = {Financial Crime and Digital Economy Research},
  version = {0.1.0},
  year    = {2026},
  url     = {https://github.com/ahmedkhubaib47/financial-crime-and-digital-economy-research}
}
```

## Author

**Ahmed Khubaib** — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS. LinkedIn: [linkedin.com/in/ahmed-khubaib47](https://www.linkedin.com/in/ahmed-khubaib47)
