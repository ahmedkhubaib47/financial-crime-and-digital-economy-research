"""Bitcoin fee-market analysis on public daily aggregates.

The daily panel is built from Blockchain.info chart series:

- ``total_fees_btc`` — total fees paid to miners per day (BTC);
- ``transactions`` — confirmed transactions per day;
- ``btc_price_usd`` — average exchange price (USD/BTC);
- ``mempool_bytes`` — mean mempool size within the day (bytes), the
  congestion proxy (sub-daily observations averaged to daily).

Derived measures:

- ``fee_per_tx_usd = total_fees_btc * btc_price_usd / transactions``
  (mean fee per confirmed transaction; the median fee is not published
  in this API, so the mean is used and labeled as such);
- ``fee_per_tx_btc = total_fees_btc / transactions`` (price-free version).

Elasticity regressions are log-log OLS of the fee measure on a demand /
congestion proxy, with Newey-West HAC standard errors and a circular
block-bootstrap confidence interval, because daily fee series are
strongly autocorrelated and heteroskedastic.  These are descriptive
associations: fees and congestion are jointly determined in the fee
auction, so no causal elasticity is claimed.  A first-difference
specification is reported alongside levels to limit spurious-regression
risk from trending series.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------------------
# Panel construction
# ---------------------------------------------------------------------------

def build_daily_panel(fees: pd.DataFrame, transactions: pd.DataFrame,
                      price: pd.DataFrame,
                      mempool: pd.DataFrame | None = None) -> pd.DataFrame:
    """Merge parsed chart series into one daily panel with derived fees.

    ``fees``/``transactions``/``price`` are daily frames from
    :func:`fincrime_research.public_data.parse_blockchain_chart`;
    ``mempool`` may be sub-daily and is averaged within each UTC date.
    Only dates present in all three daily series are kept.
    """
    def daily(frame: pd.DataFrame, name: str) -> pd.DataFrame:
        out = frame.groupby("date", as_index=False)["value"].mean()
        return out.rename(columns={"value": name})

    panel = daily(fees, "total_fees_btc")
    panel = panel.merge(daily(transactions, "transactions"), on="date")
    panel = panel.merge(daily(price, "btc_price_usd"), on="date")
    if mempool is not None:
        panel = panel.merge(daily(mempool, "mempool_bytes"), on="date",
                            how="left")
    panel["date"] = pd.to_datetime(panel["date"])
    panel = panel.sort_values("date").reset_index(drop=True)

    for col in ("total_fees_btc", "transactions", "btc_price_usd"):
        if (panel[col] <= 0).any():
            bad = panel.loc[panel[col] <= 0, "date"]
            raise ValueError(f"{col} has non-positive values on {list(bad)}")
    panel["total_fees_usd"] = panel["total_fees_btc"] * panel["btc_price_usd"]
    panel["fee_per_tx_usd"] = panel["total_fees_usd"] / panel["transactions"]
    panel["fee_per_tx_btc"] = panel["total_fees_btc"] / panel["transactions"]
    if "mempool_bytes" in panel:
        panel["mempool_mb"] = panel["mempool_bytes"] / 1e6
    return panel


def daily_fee_rates(fee_rates: pd.DataFrame) -> pd.DataFrame:
    """Average mempool.space fee-rate windows to daily medians (sat/vB)."""
    cols = [c for c in fee_rates.columns if c.startswith("fee_rate_")]
    out = fee_rates.groupby("date", as_index=False)[cols].mean()
    out["date"] = pd.to_datetime(out["date"])
    return out.sort_values("date").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Levels, volatility and regimes
# ---------------------------------------------------------------------------

def fee_level_summary(panel: pd.DataFrame,
                      column: str = "fee_per_tx_usd") -> dict:
    """Distribution summary of a daily fee series."""
    series = panel[column].dropna()
    quantiles = {f"p{int(q * 100)}": float(series.quantile(q))
                 for q in (0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99)}
    peak_idx = series.idxmax()
    return {
        "column": column,
        "n_days": int(len(series)),
        "start": str(panel.loc[series.index, "date"].min().date()),
        "end": str(panel.loc[series.index, "date"].max().date()),
        "mean": float(series.mean()),
        **quantiles,
        "max": float(series.max()),
        "max_date": str(panel.loc[peak_idx, "date"].date()),
        "share_days_above_5usd": float((series > 5).mean())
        if column.endswith("_usd") else None,
        "share_days_above_10usd": float((series > 10).mean())
        if column.endswith("_usd") else None,
    }


def yearly_fee_stats(panel: pd.DataFrame,
                     column: str = "fee_per_tx_usd") -> pd.DataFrame:
    """Per-calendar-year fee level and volatility statistics.

    Volatility is the standard deviation of daily log changes within the
    year (also reported annualized by sqrt(365) for scale only).
    """
    frame = panel[["date", column]].dropna().copy()
    frame["year"] = frame["date"].dt.year
    frame["log_change"] = np.log(frame[column]).diff()
    rows = []
    for year, group in frame.groupby("year"):
        vol = group["log_change"].std()
        rows.append({
            "year": int(year),
            "days": int(len(group)),
            "median_fee": float(group[column].median()),
            "mean_fee": float(group[column].mean()),
            "p90_fee": float(group[column].quantile(0.90)),
            "max_fee": float(group[column].max()),
            "daily_log_volatility": float(vol),
            "annualised_log_volatility": float(vol * np.sqrt(365)),
        })
    return pd.DataFrame(rows)


def rolling_regime_stats(panel: pd.DataFrame,
                         column: str = "fee_per_tx_usd",
                         window: int = 90) -> pd.DataFrame:
    """Rolling median fee and rolling volatility for regime description."""
    frame = panel[["date", column]].dropna().copy()
    log_fee = np.log(frame[column])
    frame["rolling_median_fee"] = frame[column].rolling(window).median()
    frame["rolling_volatility_30d"] = (
        log_fee.diff().rolling(30).std())
    return frame


def spike_episodes(panel: pd.DataFrame, column: str = "fee_per_tx_usd",
                   threshold_quantile: float = 0.95,
                   min_gap_days: int = 14) -> list[dict]:
    """Identify distinct high-fee episodes above a quantile threshold.

    Consecutive above-threshold days separated by less than
    ``min_gap_days`` below-threshold days are merged into one episode.
    """
    frame = panel[["date", column]].dropna().reset_index(drop=True)
    threshold = float(frame[column].quantile(threshold_quantile))
    above = frame[column] > threshold
    episodes: list[dict] = []
    start = None
    last_above = None
    for i in range(len(frame)):
        if above.iloc[i]:
            if start is None:
                start = i
            last_above = i
        elif start is not None and i - last_above > min_gap_days:
            episodes.append(_episode(frame, column, start, last_above,
                                     threshold))
            start = None
            last_above = None
    if start is not None:
        episodes.append(_episode(frame, column, start, last_above, threshold))
    return episodes


def _episode(frame: pd.DataFrame, column: str, start: int, end: int,
             threshold: float) -> dict:
    window = frame.iloc[start:end + 1]
    peak = window[column].idxmax()
    return {
        "start": str(window["date"].iloc[0].date()),
        "end": str(window["date"].iloc[-1].date()),
        "calendar_days": int((window["date"].iloc[-1]
                              - window["date"].iloc[0]).days) + 1,
        "days_above_threshold": int((window[column] > threshold).sum()),
        "threshold": threshold,
        "peak_fee": float(window[column].max()),
        "peak_date": str(frame.loc[peak, "date"].date()),
        "median_fee_in_episode": float(window[column].median()),
    }


# ---------------------------------------------------------------------------
# Elasticity estimation: OLS + Newey-West HAC + block bootstrap
# ---------------------------------------------------------------------------

def ols_hac(y: np.ndarray, x: np.ndarray, lags: int | None = None) -> dict:
    """OLS of ``y`` on a constant and ``x`` with Newey-West HAC SEs.

    Bartlett kernel; default lag length follows the common rule
    ``floor(4 * (n/100)^(2/9))``.  Returns coefficients, HAC and classical
    standard errors, t/p values (HAC), R-squared and residual diagnostics
    (Durbin-Watson, lag-1 autocorrelation).
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    n = len(y)
    if n != len(x) or n < 30:
        raise ValueError("ols_hac needs paired series of length >= 30")
    design = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(design.T @ design)
    beta = xtx_inv @ design.T @ y
    resid = y - design @ beta

    if lags is None:
        lags = int(np.floor(4 * (n / 100) ** (2 / 9)))
    # Meat of the sandwich: sum of lagged score autocovariances.
    scores = design * resid[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        weight = 1.0 - lag / (lags + 1)
        gamma = scores[lag:].T @ scores[:-lag]
        meat += weight * (gamma + gamma.T)
    cov_hac = xtx_inv @ meat @ xtx_inv
    se_hac = np.sqrt(np.diag(cov_hac))

    sigma2 = float(resid @ resid) / (n - 2)
    se_classical = np.sqrt(np.diag(sigma2 * xtx_inv))

    ss_tot = float(((y - y.mean()) ** 2).sum())
    r_squared = 1.0 - float(resid @ resid) / ss_tot
    t_stat = beta[1] / se_hac[1]
    return {
        "n": int(n),
        "intercept": float(beta[0]),
        "slope": float(beta[1]),
        "slope_se_hac": float(se_hac[1]),
        "slope_se_classical": float(se_classical[1]),
        "intercept_se_hac": float(se_hac[0]),
        "hac_lags": int(lags),
        "t_stat_hac": float(t_stat),
        "p_value_hac": float(2 * stats.t.sf(abs(t_stat), df=n - 2)),
        "r_squared": float(r_squared),
        "residual_sd": float(np.sqrt(sigma2)),
        "durbin_watson": float(np.sum(np.diff(resid) ** 2)
                               / np.sum(resid ** 2)),
        "residual_lag1_autocorr": float(
            np.corrcoef(resid[:-1], resid[1:])[0, 1]),
    }


def block_bootstrap_slope(y: np.ndarray, x: np.ndarray,
                          block_length: int = 14, reps: int = 1000,
                          seed: int = 20261215) -> dict:
    """Circular block-bootstrap CI for the OLS slope of y on x."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    n = len(y)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block_length))
    slopes = np.empty(reps)
    for r in range(reps):
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([
            (start + np.arange(block_length)) % n for start in starts
        ])[:n]
        xb, yb = x[idx], y[idx]
        slopes[r] = (np.cov(xb, yb, ddof=0)[0, 1] / np.var(xb))
    return {
        "block_length": int(block_length),
        "reps": int(reps),
        "bootstrap_se": float(slopes.std(ddof=1)),
        "ci95_low": float(np.quantile(slopes, 0.025)),
        "ci95_high": float(np.quantile(slopes, 0.975)),
    }


def elasticity_regression(panel: pd.DataFrame, fee_column: str,
                          proxy_column: str, specification: str,
                          bootstrap_reps: int = 1000) -> dict:
    """Log-log (or first-difference) fee elasticity vs a demand proxy.

    ``specification`` is ``"levels"`` (log fee on log proxy) or
    ``"differences"`` (daily log changes).  The slope is a descriptive
    elasticity; see module docstring for the endogeneity caveat.
    """
    frame = panel[["date", fee_column, proxy_column]].dropna().copy()
    frame = frame[(frame[fee_column] > 0) & (frame[proxy_column] > 0)]
    log_fee = np.log(frame[fee_column].to_numpy(dtype=float))
    log_proxy = np.log(frame[proxy_column].to_numpy(dtype=float))
    if specification == "levels":
        y, x = log_fee, log_proxy
    elif specification == "differences":
        y, x = np.diff(log_fee), np.diff(log_proxy)
    else:
        raise ValueError(f"unknown specification {specification!r}")
    result = ols_hac(y, x)
    result.update(block_bootstrap_slope(y, x, reps=bootstrap_reps))
    result.update({
        "fee_column": fee_column,
        "proxy_column": proxy_column,
        "specification": specification,
        "sample_start": str(frame["date"].min().date()),
        "sample_end": str(frame["date"].max().date()),
        "spearman_rho": float(stats.spearmanr(x, y).statistic),
        "interpretation": (
            "Descriptive log-log association. Fees and congestion are "
            "jointly determined in the fee auction and both respond to "
            "demand shocks and the BTC price; this is not a causal "
            "elasticity."),
    })
    return result
