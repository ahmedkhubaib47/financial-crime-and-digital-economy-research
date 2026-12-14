# Demonstration Summary (Synthetic Data Only)

> All numbers below come from labeled synthetic data generated to
> exercise the toolkit. They are method checks, not empirical
> findings, and not the original undergraduate survey.

## Survey toolkit demonstration

- Synthetic respondents: 400
- Cronbach's alpha, digital financial literacy: 0.804
- Cronbach's alpha, trust in digital finance: 0.842
- Scam-attempt rate (synthetic): 52.5%; scam-loss rate: 20.5%
- Logistic model odds ratio per +1 SD literacy: 0.47 (95% CI 0.34–0.64); the generator built in a protective literacy effect, so recovering
  it validates the pipeline rather than discovering a fact.

## Blockchain transaction-cost demonstration

- Synthetic daily series: 730 days
- Log-log fee elasticity wrt congestion: 1.35 (SE 0.022), R² = 0.842
- Median fee: USD 1.11; 95th percentile: USD 2.99

Figures: `fee_vs_congestion.png`, `fee_by_decile.png`.
Full machine-readable output: `demonstration_summary.json`.
