"""Run the survey-toolkit and blockchain-cost demonstrations.

Everything runs on clearly labeled synthetic data.  Outputs validate the
methods; they are not empirical findings and not the original survey.

Usage:
    python scripts/run_demonstration.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fincrime_research import (  # noqa: E402
    anonymization, association, blockchain_costs, cleaning, questionnaire,
    reliability, survey_generator,
)


def main() -> None:
    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    summary: dict = {"data_provenance": "synthetic demonstration data only"}

    # --- Survey toolkit demonstration -------------------------------------
    instrument = questionnaire.demonstration_questionnaire()
    raw = survey_generator.generate_synthetic_survey(n_respondents=400, seed=7)
    cleaned, quality = cleaning.clean_responses(raw, instrument)
    scores = cleaning.scale_scores(cleaned, instrument)
    analysis = pd.concat([cleaned, scores], axis=1)
    rel = reliability.scale_reliability(cleaned, instrument)

    summary["survey"] = {
        "synthetic_respondents": int(len(raw)),
        "data_quality": quality,
        "reliability": rel,
        "scam_attempt_rate": float(analysis["experienced_scam_attempt"].mean()),
        "scam_loss_rate": float(analysis["lost_money_to_scam"].mean()),
        "crypto_holding_rate": float(analysis["holds_crypto"].mean()),
    }
    summary["survey"]["chi_square_crypto_vs_loss"] = association.chi_square_association(
        analysis, "holds_crypto", "lost_money_to_scam"
    )
    summary["survey"]["logistic_loss_model"] = association.logistic_association(
        analysis,
        outcome="lost_money_to_scam",
        predictors=[
            "digital_financial_literacy", "trust_digital_finance",
            "holds_crypto", "experienced_scam_attempt", "age_band",
        ],
        categorical=["age_band"],
    )

    published = anonymization.anonymize_for_publication(analysis, instrument)
    summary["anonymization"] = {
        "identifier_columns_dropped": instrument.identifier_columns,
        "k_anonymity": anonymization.k_anonymity_check(
            published, ["age_band", "education"]
        ),
    }

    # --- Blockchain transaction-cost demonstration -------------------------
    series = blockchain_costs.generate_synthetic_fee_series()
    fee_model = blockchain_costs.fee_congestion_regression(series)
    deciles = blockchain_costs.fee_by_congestion_decile(series)
    summary["blockchain_costs"] = fee_model

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.scatter(series["congestion_k_pending"], series["median_fee_usd"],
               s=6, alpha=0.45)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Congestion (thousands of pending transactions, log scale)")
    ax.set_ylabel("Median fee (USD, log scale)")
    ax.set_title("Fee vs congestion (synthetic demonstration series)")
    fig.tight_layout()
    fig.savefig(results_dir / "fee_vs_congestion.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.bar(deciles["congestion_decile"].astype(str), deciles["median_fee_usd"])
    ax.set_xlabel("Congestion decile")
    ax.set_ylabel("Median fee (USD)")
    ax.set_title("Median fee by congestion decile (synthetic)")
    fig.tight_layout()
    fig.savefig(results_dir / "fee_by_decile.png", dpi=150)
    plt.close(fig)

    (results_dir / "demonstration_summary.json").write_text(
        json.dumps(summary, indent=2)
    )

    lit = rel["digital_financial_literacy"]["cronbach_alpha"]
    trust = rel["trust_digital_finance"]["cronbach_alpha"]
    logit = summary["survey"]["logistic_loss_model"]["terms"]
    lines = [
        "# Demonstration Summary (Synthetic Data Only)",
        "",
        "> All numbers below come from labeled synthetic data generated to",
        "> exercise the toolkit. They are method checks, not empirical",
        "> findings, and not the original undergraduate survey.",
        "",
        "## Survey toolkit demonstration",
        "",
        f"- Synthetic respondents: {len(raw)}",
        f"- Cronbach's alpha, digital financial literacy: {lit:.3f}",
        f"- Cronbach's alpha, trust in digital finance: {trust:.3f}",
        f"- Scam-attempt rate (synthetic): "
        f"{summary['survey']['scam_attempt_rate']:.1%}; "
        f"scam-loss rate: {summary['survey']['scam_loss_rate']:.1%}",
        f"- Logistic model odds ratio per +1 SD literacy: "
        f"{logit['digital_financial_literacy']['odds_ratio']:.2f} "
        f"(95% CI {logit['digital_financial_literacy']['or_ci95_low']:.2f}–"
        f"{logit['digital_financial_literacy']['or_ci95_high']:.2f}); "
        "the generator built in a protective literacy effect, so recovering",
        "  it validates the pipeline rather than discovering a fact.",
        "",
        "## Blockchain transaction-cost demonstration",
        "",
        f"- Synthetic daily series: {fee_model['n_days']} days",
        f"- Log-log fee elasticity wrt congestion: {fee_model['elasticity']:.2f} "
        f"(SE {fee_model['elasticity_std_error']:.3f}), "
        f"R² = {fee_model['r_squared']:.3f}",
        f"- Median fee: USD {fee_model['median_fee_usd_overall']:.2f}; "
        f"95th percentile: USD {fee_model['p95_fee_usd']:.2f}",
        "",
        "Figures: `fee_vs_congestion.png`, `fee_by_decile.png`.",
        "Full machine-readable output: `demonstration_summary.json`.",
        "",
    ]
    (results_dir / "demonstration_summary.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    print("\n".join(lines))


if __name__ == "__main__":
    main()
