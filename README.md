# Financial Crime and Digital Economy Research

Recovery of undergraduate research materials from Lahore University of Management Sciences (LUMS) on financial crime and the digital economy.

## Research Areas

- Cybercrime
- Cryptocurrency scams
- Blockchain and transaction costs
- Survey-based research
- Statistical analysis
- Financial behavior

## Implementation

Original materials are still being recovered (see `docs/recovery_log.md`).
In the meantime this repository contains a rebuilt, tested analysis
toolkit demonstrated exclusively on clearly labeled synthetic data:

- **Survey-analysis toolkit** (`src/fincrime_research/`): questionnaire
  schema definition, response cleaning and scale scoring with reverse
  coding, Cronbach's alpha reliability with item diagnostics, chi-square
  association with Cramer's V, logistic regression with odds ratios and
  Wald confidence intervals, and anonymization utilities (identifier
  removal, generalisation, small-cell suppression, k-anonymity check).
- **Blockchain transaction-cost module**: fee-versus-congestion analysis
  (log-log elasticity regression, decile tabulation) on a documented
  synthetic daily series, structured to accept a public aggregate series.
- **Research documentation** (`docs/`): methodology notes per research
  area, each marked recovery-in-progress.

```
src/fincrime_research/    questionnaire, cleaning, reliability,
                          association, anonymization, generators,
                          blockchain_costs
docs/                     methodology notes and recovery log
scripts/run_demonstration.py
tests/                    unit tests (13 tests)
results/                  demonstration summary and figures
```

## How to Run

```bash
pip install -r requirements.txt
python scripts/run_demonstration.py
python -m unittest discover -s tests
```

## Results (Synthetic Demonstration Only)

From an actual run on synthetic data. These are method checks — the
generator's built-in effects being recovered by the toolkit — not
empirical findings and not the original survey.

- Survey demonstration (400 synthetic respondents): Cronbach's alpha
  0.804 for the digital-financial-literacy scale and 0.842 for the
  trust-in-digital-finance scale; logistic model odds ratio for scam loss
  per +1 SD literacy 0.47 (95% CI 0.34–0.64), recovering the protective
  effect built into the generator.
- Blockchain cost demonstration (730 synthetic days): log-log fee
  elasticity with respect to congestion 1.35 (SE 0.022), R² = 0.842;
  median synthetic fee USD 1.11, 95th percentile USD 2.99.

Full output: `results/demonstration_summary.md` and
`results/demonstration_summary.json`. All 13 unit tests pass.

## Status

Repository reconstruction in progress. Whether these represent separate research projects is being verified against original materials before they are combined. Questionnaires, methodology, anonymized analysis and code will be recovered where authorized. The previously discussed survey of approximately 200 participants will be verified against original materials before any sample size is stated as fact.

## Integrity Notes

- No participant-level personal information is published; survey data, if included, is anonymized and aggregated.
- Unpublished research is not described as peer-reviewed.
- Synthetic demonstration data is labeled as such everywhere; it is not
  the original survey and supports no claim about any real population.

## Limitations

- The questionnaire schema is a reconstruction template, not the recovered
  original instrument.
- Synthetic fee data demonstrate the congestion-elasticity method only;
  empirical work requires a sourced public aggregate series.
- Survey associations are not causal estimates.
