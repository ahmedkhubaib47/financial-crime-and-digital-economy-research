"""Internal-consistency reliability for Likert scales (Cronbach's alpha)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .questionnaire import Questionnaire


def cronbach_alpha(item_block: pd.DataFrame) -> float:
    """Cronbach's alpha for a respondents x items matrix (listwise deletion)."""
    block = item_block.dropna().astype(float)
    k = block.shape[1]
    if k < 2 or len(block) < 3:
        raise ValueError("Need at least 2 items and 3 complete respondents")
    item_variances = block.var(axis=0, ddof=1).sum()
    total_variance = block.sum(axis=1).var(ddof=1)
    if total_variance == 0:
        raise ValueError("Total score variance is zero")
    return float(k / (k - 1) * (1.0 - item_variances / total_variance))


def item_total_correlations(item_block: pd.DataFrame) -> pd.Series:
    """Corrected item-total correlations (item vs. sum of the other items)."""
    block = item_block.dropna().astype(float)
    total = block.sum(axis=1)
    return pd.Series(
        {col: block[col].corr(total - block[col]) for col in block.columns},
        name="corrected_item_total_r",
    )


def scale_reliability(
    cleaned: pd.DataFrame, questionnaire: Questionnaire
) -> dict[str, dict]:
    """Alpha and item diagnostics for every scale in the questionnaire.

    Reverse-coded items are reflected before computation so that all items
    point in the same direction.
    """
    results: dict[str, dict] = {}
    for scale in questionnaire.scales:
        items = questionnaire.scale_items(scale)
        block = pd.DataFrame(index=cleaned.index)
        for item in items:
            values = cleaned[item.name].astype(float)
            block[item.name] = 6.0 - values if item.reverse_coded else values
        results[scale] = {
            "items": [item.name for item in items],
            "complete_respondents": int(block.dropna().shape[0]),
            "cronbach_alpha": cronbach_alpha(block),
            "item_total_correlations": {
                k: float(v) for k, v in item_total_correlations(block).items()
            },
        }
    return results
