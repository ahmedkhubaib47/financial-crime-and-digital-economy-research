# Public-Data Analysis Summary

Access date for all external data: 2026-12-15. Full machine-readable output: `public_data_summary.json`.

## Bitcoin transaction fees (real public data)

- Daily panel 2021-12-16 to 2026-12-08 (1816 days), Blockchain.info total fees x price / transactions (mean fee per confirmed transaction).
- Median fee USD 1.34; mean USD 2.55; p90 USD 5.25; p99 USD 22.52; max USD 127.21 on 2024-04-20.
- Share of days above USD 5: 10.2%; above USD 10: 4.5%.
- Elasticity [levels_vs_transactions]: slope -0.622 (HAC SE 0.157; block-bootstrap 95% CI -0.998 to -0.218; R2 0.050; n=1816, 2021-12-16 to 2026-12-08). Descriptive association, not causal.
- Elasticity [differences_vs_transactions]: slope -0.754 (HAC SE 0.075; block-bootstrap 95% CI -0.900 to -0.592; R2 0.164; n=1815, 2021-12-16 to 2026-12-08). Descriptive association, not causal.
- Elasticity [levels_vs_mempool]: slope 0.242 (HAC SE 0.024; block-bootstrap 95% CI 0.177 to 0.303; R2 0.293; n=1502, 2021-12-16 to 2026-12-08). Descriptive association, not causal.
- Elasticity [differences_vs_mempool]: slope 0.054 (HAC SE 0.008; block-bootstrap 95% CI 0.038 to 0.069; R2 0.036; n=1501, 2021-12-16 to 2026-12-08). Descriptive association, not causal.
- Elasticity [levels_btc_vs_mempool]: slope 0.263 (HAC SE 0.031; block-bootstrap 95% CI 0.175 to 0.340; R2 0.217; n=1502, 2021-12-16 to 2026-12-08). Descriptive association, not causal.
- Elasticity [levels_rate_vs_mempool]: slope 0.389 (HAC SE 0.030; block-bootstrap 95% CI 0.300 to 0.465; R2 0.484; n=898, 2023-12-16 to 2026-12-08). Descriptive association, not causal.
- mempool.space cross-check (1086 overlap days): median fee rate 2.5 sat/vB; Spearman correlation with fee per transaction 0.924.

## FBI IC3 cryptocurrency fraud (reported)

- 2022: 52,091 complaints; USD 3.85bn reported losses; average loss per complaint USD 73,819; investment share of crypto losses 66.8%.
- 2023: 69,468 complaints; USD 5.59bn reported losses; average loss per complaint USD 80,433; investment share of crypto losses 70.9%.
- 2024: 149,686 complaints; USD 9.32bn reported losses; average loss per complaint USD 62,279; investment share of crypto losses 62.4%.
- 2025: 181,565 complaints; USD 11.37bn reported losses; average loss per complaint USD 62,604; investment share of crypto losses 64.0%.
- Losses CAGR 2022-2025: 43.5% p.a.; complaints CAGR: 51.6% p.a. (2024 descriptor change inflates complaint growth; see caveats in JSON).

## Pakistan digital adoption (World Bank)

- Account ownership at a financial institution or with a mobile-money-service provider (% of population ages 15+) (FX.OWN.TOTL.ZS): Pakistan 27.3 in 2024 (first observed 10.3 in 2011).
- Mobile cellular subscriptions (per 100 people) (IT.CEL.SETS.P2): Pakistan 76.9 in 2024 (first observed 0.2 in 2000).
- Secure Internet servers (per 1 million people) (IT.NET.SECR.P6): Pakistan 109.7 in 2024 (first observed 0.5 in 2010).
- Individuals using the Internet (% of population) (IT.NET.USER.ZS): Pakistan 57.3 in 2024 (first observed 1.3 in 2001).

Figures: `btc_fee_per_tx.svg`, `fee_vs_congestion_real.svg`, `ic3_crypto_trend.svg`, `pakistan_digital_adoption.svg`.
