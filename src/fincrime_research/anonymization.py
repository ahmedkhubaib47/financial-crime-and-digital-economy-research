"""Anonymization utilities for survey microdata.

Rules enforced here before any respondent-level file leaves the analysis
environment: direct identifiers are dropped, quasi-identifiers are
generalised, and small cells are suppressed in published cross-tabulations.
Participant-level personal information is never published from this
repository.
"""

from __future__ import annotations

import hashlib

import pandas as pd

from .questionnaire import Questionnaire

AGE_GENERALISATION = {
    "18-24": "18-34", "25-34": "18-34",
    "35-44": "35-54", "45-54": "35-54",
    "55+": "55+",
}


def pseudonymise(values: pd.Series, salt: str) -> pd.Series:
    """Replace identifiers with salted SHA-256 pseudonyms (one-way)."""
    return values.astype(str).map(
        lambda v: hashlib.sha256(f"{salt}:{v}".encode()).hexdigest()[:16]
    )


def anonymize_for_publication(
    frame: pd.DataFrame, questionnaire: Questionnaire,
    generalise_age: bool = True,
) -> pd.DataFrame:
    """Drop direct identifiers and generalise quasi-identifiers."""
    out = frame.drop(columns=questionnaire.identifier_columns, errors="ignore").copy()
    if generalise_age and "age_band" in out.columns:
        out["age_band"] = out["age_band"].map(
            lambda v: AGE_GENERALISATION.get(v, v)
        )
    return out


def suppress_small_cells(
    table: pd.DataFrame, min_cell: int = 5
) -> pd.DataFrame:
    """Replace counts below ``min_cell`` with NaN in a cross-tabulation."""
    return table.where(table >= min_cell)


def k_anonymity_check(
    frame: pd.DataFrame, quasi_identifiers: list[str]
) -> dict:
    """Report the smallest equivalence-class size over quasi-identifiers."""
    sizes = frame.groupby(quasi_identifiers, dropna=False).size()
    return {
        "quasi_identifiers": quasi_identifiers,
        "equivalence_classes": int(len(sizes)),
        "min_class_size": int(sizes.min()) if len(sizes) else 0,
        "records_in_classes_below_5": int(sizes[sizes < 5].sum()),
    }
