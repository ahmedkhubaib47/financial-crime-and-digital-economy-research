"""FBI IC3 cryptocurrency-fraud aggregates, transcribed from primary reports.

Every figure below was read directly from the FBI Internet Crime
Complaint Center (IC3) report PDFs listed in ``SOURCES`` (downloaded and
text-extracted on the access date).  Nothing is taken from secondary
reporting.  Each row of :func:`ic3_table` carries its source document,
URL, access date and a precision flag, because IC3 publishes some totals
only in rounded form (e.g. "more than $10.2 billion") while descriptor
tables give exact dollar amounts.

Definitional note (important for the trend): in the 2022 and 2023
reports, cryptocurrency involvement is split across two descriptors,
"Cryptocurrency" and "Cryptocurrency Wallet"; their counts sum exactly
to the published 2023 headline (43,653 + 25,815 = 69,468 complaints) and
their losses sum to $5.587 billion, the published "more than $5.6
billion" (45% above the 2022 descriptor sum, as published).  From 2024
the reports use a single "Cryptocurrency" descriptor.  The series here
therefore sums the two descriptors for 2022-2023 to match the later
single-descriptor definition as closely as the published tables allow,
and flags the 2023->2024 jump as partly a reporting/awareness artefact
rather than pure incidence growth: complaint counts more than doubled
while losses rose 66%, and the extortion/sextortion component grew
especially fast (see the 2024 report's crime-type table).

IC3 figures are victim-reported complaints and self-reported losses.
They understate true incidence (many victims never report) and reflect
reporting propensity as well as underlying fraud.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ACCESS_DATE = "2026-12-15"

SOURCES = {
    "ic3_2022_annual": {
        "title": "FBI IC3 2022 Internet Crime Report",
        "url": "https://www.ic3.gov/AnnualReport/Reports/2022_IC3Report.pdf",
    },
    "ic3_2023_annual": {
        "title": "FBI IC3 2023 Internet Crime Report",
        "url": "https://www.ic3.gov/AnnualReport/Reports/2023_IC3Report.pdf",
    },
    "ic3_2023_crypto": {
        "title": "FBI IC3 2023 Cryptocurrency Fraud Report",
        "url": ("https://www.ic3.gov/AnnualReport/Reports/"
                "2023_IC3CryptocurrencyReport.pdf"),
    },
    "ic3_2024_annual": {
        "title": "FBI IC3 2024 Annual Report",
        "url": "https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf",
    },
    "ic3_2025_annual": {
        "title": "FBI IC3 2025 Annual Report",
        "url": "https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf",
    },
}

# (year, metric, value, unit, precision, source_key, note)
_ROWS = [
    # --- 2021 (context row, rounded as published) ---
    (2021, "crypto_investment_fraud_losses", 907_000_000, "USD",
     "rounded_as_published", "ic3_2022_annual",
     "Published as '$907 million' in the 2022 report's investment-fraud "
     "section."),
    # --- 2022 ---
    (2022, "crypto_complaints", 31_310 + 20_781, "complaints", "exact_sum",
     "ic3_2022_annual",
     "Sum of 'Cryptocurrency' (31,310) and 'Cryptocurrency Wallet' "
     "(20,781) descriptor counts."),
    (2022, "crypto_losses", 2_496_196_530 + 1_349_090_883, "USD",
     "exact_sum", "ic3_2022_annual",
     "Sum of 'Cryptocurrency' ($2,496,196,530) and 'Cryptocurrency "
     "Wallet' ($1,349,090,883) descriptor losses."),
    (2022, "crypto_investment_fraud_losses", 2_570_000_000, "USD",
     "rounded_as_published", "ic3_2022_annual",
     "Published as '$2.57 billion' (183% above 2021)."),
    (2022, "total_complaints", 800_944, "complaints", "exact",
     "ic3_2022_annual", "All IC3 complaints received in 2022."),
    (2022, "total_losses", 10_200_000_000, "USD", "rounded_as_published",
     "ic3_2022_annual", "Published as 'more than $10.2 billion'."),
    # --- 2023 ---
    (2023, "crypto_complaints", 69_468, "complaints", "exact",
     "ic3_2023_crypto",
     "Headline count; equals descriptor sum 43,653 + 25,815."),
    (2023, "crypto_losses", 3_809_090_856 + 1_778_399_729, "USD",
     "exact_sum", "ic3_2023_crypto",
     "Descriptor sum; published headline 'more than $5.6 billion', "
     "45% above 2022."),
    (2023, "crypto_investment_complaints", 32_094, "complaints", "exact",
     "ic3_2023_crypto",
     "Investment crime type with cryptocurrency nexus."),
    (2023, "crypto_investment_fraud_losses", 3_961_033_779, "USD", "exact",
     "ic3_2023_crypto",
     "Investment crime type with cryptocurrency nexus."),
    (2023, "total_complaints", 880_418, "complaints", "exact",
     "ic3_2023_annual", "All IC3 complaints received in 2023."),
    (2023, "total_losses", 12_500_000_000, "USD", "rounded_as_published",
     "ic3_2023_annual", "Published as 'exceeding $12.5 billion'."),
    # --- 2024 ---
    (2024, "crypto_complaints", 149_686, "complaints", "exact",
     "ic3_2024_annual", "Single 'Cryptocurrency' descriptor from 2024."),
    (2024, "crypto_losses", 9_322_335_911, "USD", "exact",
     "ic3_2024_annual", "Published headline '$9.3 billion', +66% vs 2023."),
    (2024, "crypto_investment_complaints", 41_557, "complaints", "exact",
     "ic3_2024_annual",
     "Investment crime type with cryptocurrency nexus."),
    (2024, "crypto_investment_fraud_losses", 5_819_531_069, "USD", "exact",
     "ic3_2024_annual",
     "Investment crime type with cryptocurrency nexus."),
    (2024, "total_complaints", 859_532, "complaints", "exact",
     "ic3_2024_annual", "All IC3 complaints received in 2024."),
    (2024, "total_losses", 16_600_000_000, "USD", "rounded_as_published",
     "ic3_2024_annual", "Published as '$16.6 billion'."),
    # --- 2025 ---
    (2025, "crypto_complaints", 181_565, "complaints", "exact",
     "ic3_2025_annual", "Single 'Cryptocurrency' descriptor; +21% vs 2024."),
    (2025, "crypto_losses", 11_366_669_732, "USD", "exact",
     "ic3_2025_annual", "Published headline '$11.366 billion', +22% vs 2024."),
    (2025, "crypto_investment_complaints", 61_559, "complaints", "exact",
     "ic3_2025_annual",
     "Investment crime type with cryptocurrency nexus."),
    (2025, "crypto_investment_fraud_losses", 7_277_868_919, "USD", "exact",
     "ic3_2025_annual",
     "Investment crime type with cryptocurrency nexus (crime-type "
     "table). The report's trend box cites $7.228 billion for the "
     "narrower 'cryptocurrency investment fraud' grouping."),
    (2025, "total_complaints", 1_008_597, "complaints", "exact",
     "ic3_2025_annual", "All IC3 complaints received in 2025."),
    (2025, "total_losses", 20_877_000_000, "USD", "rounded_as_published",
     "ic3_2025_annual", "Published as '$20.877 billion'."),
]


def ic3_table() -> pd.DataFrame:
    """Long-format cited table: one row per (year, metric)."""
    records = []
    for year, metric, value, unit, precision, source_key, note in _ROWS:
        records.append({
            "year": year,
            "metric": metric,
            "value": value,
            "unit": unit,
            "precision": precision,
            "source": SOURCES[source_key]["title"],
            "source_url": SOURCES[source_key]["url"],
            "accessed": ACCESS_DATE,
            "note": note,
        })
    return pd.DataFrame(records)


def ic3_wide() -> pd.DataFrame:
    """Wide yearly frame (2022-2025) with derived trend measures."""
    table = ic3_table()
    wide = (table[table["year"] >= 2022]
            .pivot(index="year", columns="metric", values="value")
            .reset_index())
    wide["crypto_share_of_complaints"] = (
        wide["crypto_complaints"] / wide["total_complaints"])
    # Total losses are published rounded, so this share is approximate.
    wide["crypto_share_of_losses_approx"] = (
        wide["crypto_losses"] / wide["total_losses"])
    wide["avg_loss_per_crypto_complaint"] = (
        wide["crypto_losses"] / wide["crypto_complaints"])
    wide["investment_share_of_crypto_losses"] = (
        wide["crypto_investment_fraud_losses"] / wide["crypto_losses"])
    for col in ("crypto_complaints", "crypto_losses",
                "crypto_investment_fraud_losses"):
        wide[f"{col}_growth_yoy"] = wide[col].pct_change()
    return wide


def ic3_trend_summary() -> dict:
    """Headline trend statistics computed from the cited table."""
    wide = ic3_wide()
    first, last = wide.iloc[0], wide.iloc[-1]
    years = int(last["year"] - first["year"])

    def cagr(start: float, end: float) -> float:
        return float((end / start) ** (1 / years) - 1)

    return {
        "years": [int(first["year"]), int(last["year"])],
        "crypto_complaints": {
            str(int(r.year)): int(r.crypto_complaints)
            for r in wide.itertuples()},
        "crypto_losses_usd": {
            str(int(r.year)): int(r.crypto_losses)
            for r in wide.itertuples()},
        "crypto_losses_cagr": cagr(first["crypto_losses"],
                                   last["crypto_losses"]),
        "crypto_complaints_cagr": cagr(first["crypto_complaints"],
                                       last["crypto_complaints"]),
        "crypto_losses_multiple": float(last["crypto_losses"]
                                        / first["crypto_losses"]),
        "crypto_share_of_complaints": {
            str(int(r.year)): float(r.crypto_share_of_complaints)
            for r in wide.itertuples()},
        "crypto_share_of_losses_approx": {
            str(int(r.year)): float(r.crypto_share_of_losses_approx)
            for r in wide.itertuples()},
        "avg_loss_per_crypto_complaint_usd": {
            str(int(r.year)): float(r.avg_loss_per_crypto_complaint)
            for r in wide.itertuples()},
        "investment_share_of_crypto_losses": {
            str(int(r.year)): float(r.investment_share_of_crypto_losses)
            for r in wide.itertuples()},
        "yoy_growth": {
            str(int(r.year)): {
                "complaints": (None if np.isnan(r.crypto_complaints_growth_yoy)
                               else float(r.crypto_complaints_growth_yoy)),
                "losses": (None if np.isnan(r.crypto_losses_growth_yoy)
                           else float(r.crypto_losses_growth_yoy)),
            } for r in wide.itertuples()},
        "caveats": [
            "Victim-reported complaints and self-reported losses; "
            "understates true incidence.",
            "2022-2023 sum the 'Cryptocurrency' and 'Cryptocurrency "
            "Wallet' descriptors; 2024-2025 use a single descriptor. "
            "The 2023->2024 complaint jump partly reflects reporting/"
            "classification change, not only incidence.",
            "Crypto share of total losses uses rounded published totals "
            "and is approximate.",
        ],
    }
