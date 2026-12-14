"""Response cleaning and scale scoring against a questionnaire schema."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .questionnaire import Questionnaire


def clean_responses(
    responses: pd.DataFrame, questionnaire: Questionnaire
) -> tuple[pd.DataFrame, dict]:
    """Validate raw responses against the schema.

    Out-of-range Likert values and unknown categories are set to missing;
    binary items are coerced to 0/1.  Returns the cleaned frame and a
    data-quality report counting every correction made.
    """
    out = responses.copy()
    report: dict[str, int] = {"rows_in": int(len(out))}
    for item in questionnaire.items:
        if item.name not in out.columns:
            out[item.name] = np.nan
            report[f"missing_column:{item.name}"] = int(len(out))
            continue
        if item.item_type == "likert5":
            values = pd.to_numeric(out[item.name], errors="coerce")
            invalid = values.notna() & ~values.isin([1, 2, 3, 4, 5])
            report[f"invalid_likert:{item.name}"] = int(invalid.sum())
            out[item.name] = values.where(~invalid)
        elif item.item_type == "binary":
            values = pd.to_numeric(out[item.name], errors="coerce")
            invalid = values.notna() & ~values.isin([0, 1])
            report[f"invalid_binary:{item.name}"] = int(invalid.sum())
            out[item.name] = values.where(~invalid)
        elif item.item_type == "categorical":
            invalid = out[item.name].notna() & ~out[item.name].isin(item.categories)
            report[f"invalid_category:{item.name}"] = int(invalid.sum())
            out.loc[invalid, item.name] = np.nan
    report["rows_with_any_missing"] = int(out[questionnaire.item_names].isna().any(axis=1).sum())
    return out, report


def scale_scores(
    cleaned: pd.DataFrame, questionnaire: Questionnaire,
    min_items_fraction: float = 0.75,
) -> pd.DataFrame:
    """Mean scale scores with reverse coding and a minimum-items rule.

    A respondent receives a scale score only if they answered at least
    ``min_items_fraction`` of the scale's items; otherwise the score is
    missing rather than imputed.
    """
    scores = pd.DataFrame(index=cleaned.index)
    for scale in questionnaire.scales:
        items = questionnaire.scale_items(scale)
        block = pd.DataFrame(index=cleaned.index)
        for item in items:
            values = cleaned[item.name].astype(float)
            block[item.name] = 6.0 - values if item.reverse_coded else values
        answered = block.notna().sum(axis=1)
        required = int(np.ceil(min_items_fraction * len(items)))
        scores[scale] = block.mean(axis=1).where(answered >= required)
    return scores
