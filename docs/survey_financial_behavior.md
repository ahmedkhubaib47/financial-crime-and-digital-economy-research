# Survey-Based Financial Behavior — Methodology Notes (Recovery in Progress)

Research area: survey measurement of digital-finance exposure, financial
literacy, trust and scam experience.

Rebuilt toolkit (`src/fincrime_research/`):

- `questionnaire.py` — schema contract for items, scales and identifiers
- `cleaning.py` — validation, reverse coding, minimum-items scale scoring
- `reliability.py` — Cronbach's alpha and corrected item-total correlations
- `association.py` — chi-square with Cramer's V; logistic regression with
  odds ratios and Wald confidence intervals
- `anonymization.py` — identifier removal, generalization, small-cell
  suppression, k-anonymity check

Data status: original responses are not yet recovered. The toolkit is
demonstrated on synthetic responses from a documented latent-trait
generator (`survey_generator.py`). Demonstration outputs validate the
methods; they are not findings about any real population, and they are
not the previously discussed ~200-participant survey.
