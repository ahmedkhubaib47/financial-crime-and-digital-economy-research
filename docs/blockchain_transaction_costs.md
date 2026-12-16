# Blockchain Transaction Costs — Methodology Notes

Research question: how do transaction fees respond to network
congestion, and what does that imply for the cost of using public
blockchains for small-value payments?

## Public-data implementation (real data)

`src/fincrime_research/fee_market.py` builds a daily Bitcoin panel
(2021-12-16 to 2026-12-08 as downloaded) from Blockchain.info chart
aggregates — total fees (BTC/day), confirmed transactions, market
price, mempool size — with mempool.space fee-rate percentiles as an
independent cross-check. Sources and URLs: `docs/public_data_sources.md`.

- Mean fee per transaction = total fees × price / transactions (the
  API publishes no median fee; the mean is labeled as such).
- Congestion proxy: mean mempool size within the day (bytes). At the
  5-year window the API samples mempool size roughly every 1.2 days,
  so 1,502 of 1,816 panel days have an observation; no interpolation.
- Elasticity: log-log OLS with Newey–West HAC standard errors and a
  circular block-bootstrap CI, in levels and first differences.
  Descriptive association only — fees and congestion are jointly
  determined in the fee auction, so no causal elasticity is claimed.
- Regimes: yearly level/volatility statistics, 90-day rolling median,
  and high-fee spike episodes above the 95th percentile.

Headline results are in the README and
`results/public_data_summary.md`.

## Synthetic demonstration (method check only)

`src/fincrime_research/blockchain_costs.py` retains the original
documented synthetic congestion process (built-in elasticity 1.35) used
to validate the toolkit before real data were attached. Its outputs
are labeled synthetic everywhere and support no empirical claim. The
contrast is instructive: the synthetic DGP recovers ≈1.35, while real
daily data give a much smaller descriptive mempool elasticity
(≈0.24 in levels, ≈0.05 in daily differences) and a *negative*
association with raw transaction counts — counts are a poor congestion
proxy when block capacity is near-fixed and batching/small-transaction
composition varies.

## Recovery status

Original undergraduate materials for this research area are still
being recovered (see `docs/recovery_log.md`); the public-data analysis
above is new work built for this repository, not the recovered
original.
