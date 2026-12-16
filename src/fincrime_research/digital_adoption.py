"""Digital-adoption context for Pakistan from World Bank indicators.

Descriptive only.  These series (internet use, account ownership, mobile
subscriptions, secure servers) describe the exposure surface for
digital financial crime in Pakistan relative to India and Bangladesh.
No causal claim linking adoption to fraud incidence is made or
supported by these aggregates; the FBI IC3 series in
:mod:`fincrime_research.ic3` is US-reported data and is juxtaposed for
context, not merged into a cross-country fraud model.

Data-quality notes that the analysis surfaces rather than hides:

- Pakistan's internet-use series (IT.NET.USER.ZS) has no observations
  for 2021-2023 in the World Bank vintage accessed, and jumps from
  about 19% (2020) to about 57% (2024).  A break of that size over a
  gap is consistent with a source/methodology revision in the
  underlying ITU series; the values are reported as published, the gap
  is shown in figures, and no interpolation is performed.
- Account ownership (FX.OWN.TOTL.ZS) is from the Global Findex survey
  and exists only for survey years (2011, 2014, 2017, 2021, 2024).
- Mobile subscriptions per 100 people can exceed 100 (multiple SIMs)
  and are not a count of unique users.
"""

from __future__ import annotations

import pandas as pd


def tidy_world_bank(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Concatenate parsed indicator frames into one tidy table."""
    tidy = pd.concat(frames, ignore_index=True)
    return (tidy.sort_values(["indicator_code", "country_code", "year"])
            .reset_index(drop=True))


def series_for(tidy: pd.DataFrame, indicator: str,
               country: str = "PAK") -> pd.DataFrame:
    """Observed (non-null) years for one indicator/country, sorted."""
    out = tidy[(tidy["indicator_code"] == indicator)
               & (tidy["country_code"] == country)
               & tidy["value"].notna()]
    return out.sort_values("year").reset_index(drop=True)


def adoption_summary(tidy: pd.DataFrame) -> dict:
    """Pakistan headline values, changes and comparator gaps.

    For each indicator: Pakistan's first/last observed values, the
    change over the last decade of observations, missing-year gaps in
    the observed span, and the latest-year values for comparators.
    """
    summary: dict = {}
    for indicator, group in tidy.groupby("indicator_code"):
        pak = series_for(tidy, indicator, "PAK")
        if pak.empty:
            continue
        first, last = pak.iloc[0], pak.iloc[-1]
        observed_years = set(pak["year"])
        gaps = [int(y) for y in range(int(first["year"]),
                                      int(last["year"]) + 1)
                if y not in observed_years]
        # Change over roughly the last ten observed years.
        decade = pak[pak["year"] >= last["year"] - 10]
        decade_first = decade.iloc[0]
        comparators = {}
        for country in ("IND", "BGD"):
            comp = series_for(tidy, indicator, country)
            if not comp.empty:
                row = comp.iloc[-1]
                comparators[country] = {
                    "year": int(row["year"]),
                    "value": float(row["value"]),
                }
        summary[indicator] = {
            "indicator_name": str(first["indicator"]),
            "pakistan_first": {"year": int(first["year"]),
                               "value": float(first["value"])},
            "pakistan_latest": {"year": int(last["year"]),
                                "value": float(last["value"])},
            "pakistan_observations": int(len(pak)),
            "missing_years_in_span": gaps,
            "change_last_decade": {
                "from_year": int(decade_first["year"]),
                "from_value": float(decade_first["value"]),
                "to_year": int(last["year"]),
                "to_value": float(last["value"]),
                "change": float(last["value"] - decade_first["value"]),
            },
            "comparators_latest": comparators,
        }
    return summary


def findex_change(tidy: pd.DataFrame, country: str = "PAK") -> dict:
    """Account-ownership change between first and last Findex waves."""
    pak = series_for(tidy, "FX.OWN.TOTL.ZS", country)
    waves = {str(int(r.year)): float(r.value) for r in pak.itertuples()}
    first, last = pak.iloc[0], pak.iloc[-1]
    return {
        "country": country,
        "waves": waves,
        "change_pp_first_to_last": float(last["value"] - first["value"]),
        "note": "Global Findex survey years only; percentage points.",
    }
