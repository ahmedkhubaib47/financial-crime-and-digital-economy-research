"""Synthetic survey-response generator for toolkit demonstration.

IMPORTANT: these are simulated responses generated from documented latent
traits so the analysis toolkit can be exercised and tested.  They are NOT
the original undergraduate survey data, NOT the previously discussed
~200-participant sample, and support no empirical claim about any real
population.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _likert(latent: np.ndarray, rng: np.random.Generator,
            noise_sd: float = 0.85) -> np.ndarray:
    """Discretise a latent trait into 1-5 responses via fixed thresholds."""
    observed = latent + rng.normal(0, noise_sd, size=len(latent))
    thresholds = np.array([-1.15, -0.38, 0.38, 1.15])
    return (np.digitize(observed, thresholds) + 1).astype(float)


def generate_synthetic_survey(n_respondents: int = 400, seed: int = 7) -> pd.DataFrame:
    """Generate synthetic responses to the demonstration questionnaire.

    Latent structure (documented so results are interpretable as method
    checks): digital financial literacy and trust are correlated traits;
    scam-loss probability decreases with literacy and increases with crypto
    holding and scam-attempt exposure.
    """
    rng = np.random.default_rng(seed)
    n = n_respondents

    age_band = rng.choice(
        ["18-24", "25-34", "35-44", "45-54", "55+"], size=n,
        p=[0.30, 0.30, 0.20, 0.12, 0.08],
    )
    education = rng.choice(
        ["secondary", "bachelor", "master", "other"], size=n,
        p=[0.25, 0.50, 0.18, 0.07],
    )
    literacy = rng.normal(0, 1, n) + np.select(
        [education == "master", education == "bachelor"], [0.45, 0.2], default=-0.15
    )
    trust = 0.45 * literacy + rng.normal(0, 0.9, n)

    uses_mobile = (rng.random(n) < 1 / (1 + np.exp(-(0.4 + 0.5 * literacy)))).astype(int)
    holds_crypto = (rng.random(n) < 1 / (1 + np.exp(-(-1.1 + 0.35 * trust)))).astype(int)
    scam_attempt = (rng.random(n) < 0.55).astype(int)
    loss_logit = -2.3 - 0.55 * literacy + 0.7 * holds_crypto + 1.15 * scam_attempt
    lost_money = (rng.random(n) < 1 / (1 + np.exp(-loss_logit))).astype(int)

    frame = pd.DataFrame({
        "respondent_ref": [f"R{i:05d}" for i in range(1, n + 1)],
        "age_band": age_band,
        "education": education,
        "uses_mobile_banking": uses_mobile,
        "holds_crypto": holds_crypto,
        "experienced_scam_attempt": scam_attempt,
        "lost_money_to_scam": lost_money,
        "dfl_verify_sender": _likert(literacy, rng),
        # Reverse-worded item: agreement indicates LOW literacy.
        "dfl_otp_sharing": _likert(-literacy, rng),
        "dfl_url_check": _likert(literacy, rng),
        "dfl_2fa": _likert(literacy, rng),
        "trust_banks_digital": _likert(trust, rng),
        "trust_crypto_platforms": _likert(trust, rng),
        "trust_cash_safer": _likert(-trust, rng),
        "trust_regulation": _likert(trust, rng),
    })
    # Inject a small amount of item non-response to exercise cleaning.
    likert_cols = [c for c in frame.columns if c.startswith(("dfl_", "trust_"))]
    for col in likert_cols:
        mask = rng.random(n) < 0.02
        frame.loc[mask, col] = np.nan
    return frame
