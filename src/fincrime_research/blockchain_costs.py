"""Blockchain transaction-cost analysis: fees versus network congestion.

Demonstration module.  Fee-market data here are synthetic, generated from a
documented congestion process resembling public aggregate fee statistics
(daily median fee rising convexly with mempool congestion).  The module is
structured so a recovered or public aggregate series can replace the
synthetic one without changing the analysis code.  No figure produced from
the synthetic series is an empirical finding about any real network.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def generate_synthetic_fee_series(days: int = 730, seed: int = 11) -> pd.DataFrame:
    """Daily synthetic congestion and median-fee series (documented DGP).

    Congestion follows a mean-reverting AR(1) in logs with weekly seasonality
    and occasional demand shocks; the median fee responds convexly
    (elasticity > 1) to congestion, as in auction-style fee markets.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2023-01-01", periods=days, freq="D")
    weekly = 0.18 * np.sin(2 * np.pi * dates.dayofweek.to_numpy() / 7.0)

    log_congestion = np.empty(days)
    log_congestion[0] = 3.4
    shocks = rng.normal(0, 0.16, days)
    shock_days = rng.random(days) < 0.02
    shocks[shock_days] += rng.uniform(0.5, 1.1, int(shock_days.sum()))
    for t in range(1, days):
        log_congestion[t] = (
            3.4 + 0.86 * (log_congestion[t - 1] - 3.4) + weekly[t] + shocks[t]
        )
    congestion = np.exp(log_congestion)  # thousands of pending transactions

    # Convex fee response: log fee = a + b * log congestion, b > 1.
    log_fee = -4.6 + 1.35 * log_congestion + rng.normal(0, 0.22, days)
    median_fee_usd = np.exp(log_fee)
    tx_count = np.round(240_000 * np.exp(0.25 * (log_congestion - 3.4))
                        * rng.uniform(0.92, 1.08, days)).astype(int)

    return pd.DataFrame({
        "date": dates.date,
        "congestion_k_pending": np.round(congestion, 2),
        "median_fee_usd": np.round(median_fee_usd, 4),
        "transactions": tx_count,
        "data_provenance": "synthetic",
    })


def fee_congestion_regression(series: pd.DataFrame) -> dict:
    """OLS of log median fee on log congestion (elasticity estimate)."""
    x = np.log(series["congestion_k_pending"].to_numpy(dtype=float))
    y = np.log(series["median_fee_usd"].to_numpy(dtype=float))
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    return {
        "n_days": int(len(series)),
        "elasticity": float(slope),
        "elasticity_std_error": float(std_err),
        "intercept": float(intercept),
        "r_squared": float(r_value ** 2),
        "p_value": float(p_value),
        "spearman_rho": float(stats.spearmanr(x, y).statistic),
        "median_fee_usd_overall": float(series["median_fee_usd"].median()),
        "p95_fee_usd": float(series["median_fee_usd"].quantile(0.95)),
        "note": "Synthetic demonstration series; not an empirical estimate.",
    }


def fee_by_congestion_decile(series: pd.DataFrame) -> pd.DataFrame:
    """Median fee within congestion deciles (nonparametric shape check)."""
    out = series.copy()
    out["congestion_decile"] = pd.qcut(
        out["congestion_k_pending"], 10, labels=list(range(1, 11))
    )
    return out.groupby("congestion_decile", observed=True).agg(
        days=("date", "count"),
        mean_congestion_k=("congestion_k_pending", "mean"),
        median_fee_usd=("median_fee_usd", "median"),
        p90_fee_usd=("median_fee_usd", lambda s: s.quantile(0.90)),
    ).reset_index()
