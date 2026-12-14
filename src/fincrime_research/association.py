"""Association analysis: chi-square tests and logistic regression.

Used to examine, for example, whether scam-loss experience is associated
with digital-financial-literacy scores, crypto holding, or age band.
Effect sizes and uncertainty are reported alongside p-values; associations
in survey data are not causal claims.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


def chi_square_association(
    frame: pd.DataFrame, row_var: str, col_var: str
) -> dict:
    """Chi-square test of independence with Cramer's V effect size."""
    table = pd.crosstab(frame[row_var], frame[col_var])
    chi2, p_value, dof, expected = stats.chi2_contingency(table)
    n = table.to_numpy().sum()
    r, c = table.shape
    cramers_v = float(np.sqrt(chi2 / (n * (min(r, c) - 1)))) if min(r, c) > 1 else 0.0
    return {
        "row_var": row_var,
        "col_var": col_var,
        "n": int(n),
        "chi2": float(chi2),
        "dof": int(dof),
        "p_value": float(p_value),
        "cramers_v": cramers_v,
        "min_expected_count": float(expected.min()),
        "contingency_table": {
            str(i): {str(j): int(table.loc[i, j]) for j in table.columns}
            for i in table.index
        },
    }


def logistic_association(
    frame: pd.DataFrame, outcome: str, predictors: list[str],
    categorical: list[str] | None = None,
) -> dict:
    """Logistic regression of a binary outcome on survey predictors.

    Numeric predictors are standardised, so odds ratios are per one
    standard deviation.  Standard errors come from the inverse Hessian of
    the unpenalised log-likelihood evaluated at the fitted coefficients
    (large-sample approximation).
    """
    categorical = categorical or []
    data = frame[[outcome] + predictors].dropna().copy()
    y = data[outcome].astype(int).to_numpy()

    design_parts = []
    names: list[str] = []
    numeric = [p for p in predictors if p not in categorical]
    if numeric:
        scaler = StandardScaler()
        design_parts.append(scaler.fit_transform(data[numeric].astype(float)))
        names.extend(numeric)
    for col in categorical:
        dummies = pd.get_dummies(data[col], prefix=col, drop_first=True, dtype=float)
        design_parts.append(dummies.to_numpy())
        names.extend(dummies.columns.tolist())
    X = np.hstack(design_parts) if design_parts else np.empty((len(data), 0))

    # Effectively unpenalised fit (large C) across scikit-learn versions.
    model = LogisticRegression(C=1e6, max_iter=1000, solver="lbfgs")
    model.fit(X, y)
    coef = model.coef_[0]
    intercept = float(model.intercept_[0])

    # Wald standard errors via inverse Fisher information.
    X_aug = np.hstack([np.ones((len(data), 1)), X])
    beta = np.concatenate([[intercept], coef])
    p_hat = 1.0 / (1.0 + np.exp(-(X_aug @ beta)))
    weights = p_hat * (1.0 - p_hat)
    fisher = (X_aug * weights[:, None]).T @ X_aug
    covariance = np.linalg.inv(fisher)
    std_errors = np.sqrt(np.diag(covariance))[1:]

    terms = {}
    for name, b, se in zip(names, coef, std_errors):
        z = b / se if se > 0 else 0.0
        terms[name] = {
            "coefficient": float(b),
            "std_error": float(se),
            "odds_ratio": float(np.exp(b)),
            "or_ci95_low": float(np.exp(b - 1.96 * se)),
            "or_ci95_high": float(np.exp(b + 1.96 * se)),
            "p_value": float(2 * stats.norm.sf(abs(z))),
        }
    return {
        "outcome": outcome,
        "n": int(len(data)),
        "events": int(y.sum()),
        "event_rate": float(y.mean()),
        "intercept": intercept,
        "terms": terms,
        "note": "Associational model on survey data; not a causal estimate.",
    }
