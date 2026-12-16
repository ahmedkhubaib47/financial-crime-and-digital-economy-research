"""Run the public-data analysis: Bitcoin fees, IC3 fraud, Pakistan adoption.

Reads cached raw payloads from ``data/raw/`` (see
``scripts/download_public_data.py``).  With ``--download`` it refreshes
the cache first.  If the Bitcoin cache is unavailable and downloading
fails, the fee-market section falls back to the clearly labeled
synthetic series and every affected output says "simulated".

Outputs:
- ``results/public_data_summary.json`` / ``.md``
- ``results/btc_fee_per_tx.svg``, ``results/fee_vs_congestion_real.svg``,
  ``results/ic3_crypto_trend.svg``,
  ``results/pakistan_digital_adoption.svg``
- ``data/sample/ic3_crypto_aggregates.csv`` (cited table),
  ``data/sample/world_bank_digital_adoption.csv`` (tidy),
  ``data/sample/bitcoin_daily_fees.csv`` (derived daily panel)

Usage:
    python scripts/run_public_data_analysis.py [--download]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fincrime_research import (  # noqa: E402
    blockchain_costs, digital_adoption, fee_market, ic3, public_data,
)

RAW_DIR = REPO_ROOT / "data" / "raw"
SAMPLE_DIR = REPO_ROOT / "data" / "sample"
RESULTS_DIR = REPO_ROOT / "results"
plt.rcParams.update({"svg.fonttype": "none", "path.simplify": True,
                     "figure.dpi": 110})


def load_payload(name: str):
    return public_data.load_cached(RAW_DIR, name)


def bitcoin_section(summary: dict) -> pd.DataFrame | None:
    """Fee-market analysis on real data; synthetic fallback if no cache."""
    payloads = {chart: load_payload(f"blockchain_{chart}_5years")
                for chart in ("transaction-fees", "n-transactions",
                              "market-price")}
    mempool_payload = load_payload("blockchain_mempool-size")
    if any(p is None for p in payloads.values()):
        summary["bitcoin_fees"] = _synthetic_fallback()
        return None

    fees = public_data.parse_blockchain_chart(
        payloads["transaction-fees"], "transaction-fees")
    txs = public_data.parse_blockchain_chart(
        payloads["n-transactions"], "n-transactions")
    price = public_data.parse_blockchain_chart(
        payloads["market-price"], "market-price")
    mempool = None
    validation = {
        "transaction-fees": public_data.validate_daily_series(
            fees, "transaction-fees"),
        "n-transactions": public_data.validate_daily_series(
            txs, "n-transactions"),
        "market-price": public_data.validate_daily_series(
            price, "market-price"),
    }
    if mempool_payload is not None:
        mempool = public_data.parse_blockchain_chart(
            mempool_payload, "mempool-size")
        validation["mempool-size"] = {
            "rows": int(len(mempool)),
            "start": str(mempool["date"].min()),
            "end": str(mempool["date"].max()),
            "note": "sub-daily observations averaged to daily means",
        }

    panel = fee_market.build_daily_panel(fees, txs, price, mempool)
    section: dict = {
        "data_provenance": "real public data (Blockchain.info Charts API)",
        "validation": validation,
        "fee_per_tx_usd": fee_market.fee_level_summary(panel),
        "fee_per_tx_btc": fee_market.fee_level_summary(
            panel, "fee_per_tx_btc"),
        "yearly": fee_market.yearly_fee_stats(panel).to_dict("records"),
        "spike_episodes_p95": fee_market.spike_episodes(panel),
        "elasticity": {},
    }
    specs = [
        ("levels_vs_transactions", "fee_per_tx_usd", "transactions",
         "levels"),
        ("differences_vs_transactions", "fee_per_tx_usd", "transactions",
         "differences"),
    ]
    if "mempool_mb" in panel and panel["mempool_mb"].notna().sum() > 300:
        specs += [
            ("levels_vs_mempool", "fee_per_tx_usd", "mempool_mb",
             "levels"),
            ("differences_vs_mempool", "fee_per_tx_usd", "mempool_mb",
             "differences"),
            ("levels_btc_vs_mempool", "fee_per_tx_btc", "mempool_mb",
             "levels"),
        ]
    for key, fee_col, proxy_col, spec in specs:
        section["elasticity"][key] = fee_market.elasticity_regression(
            panel, fee_col, proxy_col, spec)

    # Independent cross-check: mempool.space median fee rate (sat/vB).
    rates_payload = load_payload("mempool_fee_rates_3y")
    if rates_payload is not None:
        rates = fee_market.daily_fee_rates(
            public_data.parse_mempool_fee_rates(rates_payload))
        merged = panel.merge(rates, on="date", how="inner")
        section["mempool_space_crosscheck"] = {
            "source": public_data.mempool_fee_rates_url("3y"),
            "overlap_days": int(len(merged)),
            "median_fee_rate_sat_vb": float(
                merged["fee_rate_p50"].median()),
            "p90_fee_rate_sat_vb": float(
                merged["fee_rate_p50"].quantile(0.90)),
            "spearman_fee_per_tx_vs_median_rate": float(
                merged[["fee_per_tx_usd", "fee_rate_p50"]]
                .corr(method="spearman").iloc[0, 1]),
        }
        if "mempool_mb" in merged:
            section["elasticity"]["levels_rate_vs_mempool"] = (
                fee_market.elasticity_regression(
                    merged, "fee_rate_p50", "mempool_mb", "levels"))
    summary["bitcoin_fees"] = section
    return panel


def _synthetic_fallback() -> dict:
    """Labeled simulated fallback when no real cache is available."""
    series = blockchain_costs.generate_synthetic_fee_series()
    model = blockchain_costs.fee_congestion_regression(series)
    return {
        "data_provenance": "SIMULATED fallback — real download/cache "
                           "unavailable; not empirical",
        "simulated_elasticity": model,
    }


def ic3_section(summary: dict) -> pd.DataFrame:
    table = ic3.ic3_table()
    summary["ic3_crypto_fraud"] = ic3.ic3_trend_summary()
    summary["ic3_sources"] = ic3.SOURCES
    return table


def adoption_section(summary: dict) -> pd.DataFrame | None:
    frames = []
    for indicator in public_data.WORLD_BANK_INDICATORS:
        payload = load_payload(f"worldbank_{indicator}")
        if payload is None:
            summary["pakistan_digital_adoption"] = {
                "data_provenance": "unavailable — World Bank cache missing"}
            return None
        frames.append(public_data.parse_world_bank(payload, indicator))
    tidy = digital_adoption.tidy_world_bank(frames)
    summary["pakistan_digital_adoption"] = {
        "data_provenance": "real public data (World Bank API v2)",
        "indicators": digital_adoption.adoption_summary(tidy),
        "findex_pakistan": digital_adoption.findex_change(tidy, "PAK"),
        "caveats": [
            "Pakistan internet use has no 2021-2023 observations in this "
            "vintage and jumps 2020->2024; treated as a likely series "
            "break, not interpolated.",
            "Account ownership is Global Findex survey years only.",
            "Descriptive exposure context only; no causal link to fraud "
            "incidence is estimated.",
        ],
    }
    return tidy


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def fig_fee_levels(panel: pd.DataFrame) -> None:
    regime = fee_market.rolling_regime_stats(panel)
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.plot(panel["date"], panel["fee_per_tx_usd"], lw=0.5, alpha=0.45,
            label="Daily mean fee per transaction")
    ax.plot(regime["date"], regime["rolling_median_fee"], lw=1.8,
            label="90-day rolling median")
    ax.set_yscale("log")
    ax.set_ylabel("USD per transaction (log scale)")
    ax.set_title("Bitcoin mean fee per transaction, daily "
                 "(Blockchain.info aggregates)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(alpha=0.25, which="both")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "btc_fee_per_tx.svg")
    plt.close(fig)


def fig_fee_vs_congestion(panel: pd.DataFrame, summary: dict) -> None:
    proxy = "mempool_mb" if "mempool_mb" in panel else "transactions"
    frame = panel[["fee_per_tx_usd", proxy]].dropna()
    frame = frame[(frame > 0).all(axis=1)]
    x, y = np.log(frame[proxy]), np.log(frame["fee_per_tx_usd"])
    fit = fee_market.ols_hac(y.to_numpy(), x.to_numpy())
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.scatter(frame[proxy], frame["fee_per_tx_usd"], s=5, alpha=0.35,
               rasterized=True)
    xs = np.linspace(x.min(), x.max(), 50)
    ax.plot(np.exp(xs), np.exp(fit["intercept"] + fit["slope"] * xs),
            color="crimson", lw=1.6,
            label=f"log-log OLS slope = {fit['slope']:.2f} "
                  f"(HAC SE {fit['slope_se_hac']:.2f})")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Mean mempool size (MB, log scale)" if proxy == "mempool_mb"
                  else "Confirmed transactions/day (log scale)")
    ax.set_ylabel("Mean fee per transaction (USD, log scale)")
    ax.set_title("Bitcoin fees vs congestion (real daily data)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(alpha=0.25, which="both")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "fee_vs_congestion_real.svg")
    plt.close(fig)


def fig_ic3() -> None:
    wide = ic3.ic3_wide()
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    ax.bar(wide["year"].astype(str), wide["crypto_losses"] / 1e9,
           color="#4C72B0", alpha=0.85, label="Reported losses (USD bn)")
    for _, row in wide.iterrows():
        ax.annotate(f"${row['crypto_losses'] / 1e9:.1f}bn",
                    (str(int(row["year"])), row["crypto_losses"] / 1e9),
                    ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("Reported crypto-related losses (USD billions)")
    ax2 = ax.twinx()
    ax2.plot(wide["year"].astype(str), wide["crypto_complaints"] / 1000,
             color="crimson", marker="o", lw=1.8,
             label="Complaints (thousands)")
    ax2.set_ylabel("Complaints (thousands)")
    ax.set_title("FBI IC3 cryptocurrency-related complaints and losses")
    ax.annotate("single descriptor\nfrom 2024", xy=(2, 9.3),
                xytext=(1.1, 10.6), fontsize=8,
                arrowprops={"arrowstyle": "->", "lw": 0.8})
    handles, labels = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(handles + h2, labels + l2, frameon=False, fontsize=8,
              loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "ic3_crypto_trend.svg")
    plt.close(fig)


def fig_adoption(tidy: pd.DataFrame) -> None:
    titles = {
        "IT.NET.USER.ZS": "Internet use (% of population)",
        "FX.OWN.TOTL.ZS": "Account ownership, ages 15+ (% , Findex)",
        "IT.CEL.SETS.P2": "Mobile subscriptions (per 100 people)",
        "IT.NET.SECR.P6": "Secure Internet servers (per 1m people)",
    }
    fig, axes = plt.subplots(2, 2, figsize=(9.0, 6.4), sharex=True)
    for ax, (indicator, title) in zip(axes.flat, titles.items()):
        for country, style in (("PAK", "-o"), ("IND", "--s"), ("BGD", ":^")):
            series = digital_adoption.series_for(tidy, indicator, country)
            # Break the line across missing years instead of interpolating.
            full = series.set_index("year")["value"].reindex(
                range(int(series["year"].min()),
                      int(series["year"].max()) + 1))
            ax.plot(full.index, full.values, style, ms=3, lw=1.4,
                    label=country)
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.25)
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Digital adoption: Pakistan vs India and Bangladesh "
                 "(World Bank)")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "pakistan_digital_adoption.svg")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Markdown summary
# ---------------------------------------------------------------------------

def write_markdown(summary: dict) -> str:
    btc = summary["bitcoin_fees"]
    lines = ["# Public-Data Analysis Summary", "",
             f"Access date for all external data: "
             f"{public_data.ACCESS_DATE}. Full machine-readable output: "
             "`public_data_summary.json`.", ""]
    lines += ["## Bitcoin transaction fees (real public data)", ""]
    if "fee_per_tx_usd" in btc:
        f = btc["fee_per_tx_usd"]
        lines += [
            f"- Daily panel {f['start']} to {f['end']} ({f['n_days']} days), "
            "Blockchain.info total fees x price / transactions "
            "(mean fee per confirmed transaction).",
            f"- Median fee USD {f['p50']:.2f}; mean USD {f['mean']:.2f}; "
            f"p90 USD {f['p90']:.2f}; p99 USD {f['p99']:.2f}; max "
            f"USD {f['max']:.2f} on {f['max_date']}.",
            f"- Share of days above USD 5: {f['share_days_above_5usd']:.1%}; "
            f"above USD 10: {f['share_days_above_10usd']:.1%}.",
        ]
        for key, est in btc["elasticity"].items():
            lines.append(
                f"- Elasticity [{key}]: slope {est['slope']:.3f} "
                f"(HAC SE {est['slope_se_hac']:.3f}; block-bootstrap 95% CI "
                f"{est['ci95_low']:.3f} to {est['ci95_high']:.3f}; "
                f"R2 {est['r_squared']:.3f}; n={est['n']}, "
                f"{est['sample_start']} to {est['sample_end']}). "
                "Descriptive association, not causal.")
        if "mempool_space_crosscheck" in btc:
            c = btc["mempool_space_crosscheck"]
            lines.append(
                f"- mempool.space cross-check ({c['overlap_days']} overlap "
                f"days): median fee rate {c['median_fee_rate_sat_vb']:.1f} "
                f"sat/vB; Spearman correlation with fee per transaction "
                f"{c['spearman_fee_per_tx_vs_median_rate']:.3f}.")
    else:
        lines.append(f"- {btc['data_provenance']}")
    lines += ["", "## FBI IC3 cryptocurrency fraud (reported)", ""]
    trend = summary["ic3_crypto_fraud"]
    for year in ("2022", "2023", "2024", "2025"):
        lines.append(
            f"- {year}: {trend['crypto_complaints'][year]:,} complaints; "
            f"USD {trend['crypto_losses_usd'][year] / 1e9:.2f}bn reported "
            f"losses; average loss per complaint USD "
            f"{trend['avg_loss_per_crypto_complaint_usd'][year]:,.0f}; "
            f"investment share of crypto losses "
            f"{trend['investment_share_of_crypto_losses'][year]:.1%}.")
    lines.append(
        f"- Losses CAGR 2022-2025: {trend['crypto_losses_cagr']:.1%} p.a.; "
        f"complaints CAGR: {trend['crypto_complaints_cagr']:.1%} p.a. "
        "(2024 descriptor change inflates complaint growth; see caveats "
        "in JSON).")
    lines += ["", "## Pakistan digital adoption (World Bank)", ""]
    adoption = summary["pakistan_digital_adoption"]
    if "indicators" in adoption:
        for code, info in adoption["indicators"].items():
            latest = info["pakistan_latest"]
            lines.append(
                f"- {info['indicator_name']} ({code}): Pakistan "
                f"{latest['value']:.1f} in {latest['year']} "
                f"(first observed {info['pakistan_first']['value']:.1f} in "
                f"{info['pakistan_first']['year']}).")
    lines += ["", "Figures: `btc_fee_per_tx.svg`, "
              "`fee_vs_congestion_real.svg`, `ic3_crypto_trend.svg`, "
              "`pakistan_digital_adoption.svg`.", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true",
                        help="refresh data/raw cache before analysis")
    args = parser.parse_args()
    if args.download:
        subprocess.run([sys.executable,
                        str(REPO_ROOT / "scripts" /
                            "download_public_data.py")], check=False)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    summary: dict = {"access_date": public_data.ACCESS_DATE,
                     "sources": {
                         "blockchain_info": {
                             chart: public_data.blockchain_chart_url(chart)
                             for chart in public_data.BLOCKCHAIN_CHARTS},
                         "mempool_space":
                             public_data.mempool_fee_rates_url("3y"),
                         "world_bank": {
                             ind: public_data.world_bank_url(ind)
                             for ind in public_data.WORLD_BANK_INDICATORS},
                     }}

    panel = bitcoin_section(summary)
    if panel is not None:
        panel_out = panel.copy()
        panel_out["date"] = panel_out["date"].dt.date
        panel_out.to_csv(SAMPLE_DIR / "bitcoin_daily_fees.csv", index=False)
        fig_fee_levels(panel)
        fig_fee_vs_congestion(panel, summary)

    ic3_table = ic3_section(summary)
    ic3_table.to_csv(SAMPLE_DIR / "ic3_crypto_aggregates.csv", index=False)
    fig_ic3()

    tidy = adoption_section(summary)
    if tidy is not None:
        tidy.to_csv(SAMPLE_DIR / "world_bank_digital_adoption.csv",
                    index=False)
        fig_adoption(tidy)

    (RESULTS_DIR / "public_data_summary.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8")
    markdown = write_markdown(summary)
    (RESULTS_DIR / "public_data_summary.md").write_text(
        markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
