"""Tests for the financial-crime research toolkit (synthetic data only)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fincrime_research import (  # noqa: E402
    anonymization, association, blockchain_costs, cleaning, questionnaire,
    reliability, survey_generator,
)


class TestQuestionnaireAndCleaning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.instrument = questionnaire.demonstration_questionnaire()
        cls.raw = survey_generator.generate_synthetic_survey(300, seed=3)
        cls.cleaned, cls.quality = cleaning.clean_responses(cls.raw, cls.instrument)

    def test_schema_scales(self):
        self.assertEqual(
            set(self.instrument.scales),
            {"digital_financial_literacy", "trust_digital_finance"},
        )
        self.assertEqual(self.instrument.identifier_columns, ["respondent_ref"])

    def test_invalid_values_flagged_and_removed(self):
        dirty = self.raw.copy()
        dirty.loc[dirty.index[:5], "dfl_2fa"] = 9
        dirty.loc[dirty.index[:3], "age_band"] = "unknown_band"
        cleaned, report = cleaning.clean_responses(dirty, self.instrument)
        self.assertEqual(report["invalid_likert:dfl_2fa"], 5)
        self.assertEqual(report["invalid_category:age_band"], 3)
        self.assertTrue(cleaned["dfl_2fa"].dropna().isin([1, 2, 3, 4, 5]).all())

    def test_scale_scores_reverse_coding_and_range(self):
        scores = cleaning.scale_scores(self.cleaned, self.instrument)
        for scale in self.instrument.scales:
            observed = scores[scale].dropna()
            self.assertTrue(((observed >= 1) & (observed <= 5)).all())
            self.assertGreater(len(observed), 250)


class TestReliability(unittest.TestCase):
    def test_alpha_high_for_coherent_items(self):
        rng = np.random.default_rng(0)
        latent = rng.normal(0, 1, 500)
        block = pd.DataFrame({
            f"item_{i}": latent + rng.normal(0, 0.4, 500) for i in range(4)
        })
        self.assertGreater(reliability.cronbach_alpha(block), 0.85)

    def test_alpha_low_for_noise_items(self):
        rng = np.random.default_rng(1)
        block = pd.DataFrame(rng.normal(0, 1, (500, 4)),
                             columns=[f"item_{i}" for i in range(4)])
        self.assertLess(abs(reliability.cronbach_alpha(block)), 0.2)

    def test_synthetic_scales_reliable(self):
        instrument = questionnaire.demonstration_questionnaire()
        raw = survey_generator.generate_synthetic_survey(400, seed=7)
        cleaned, _ = cleaning.clean_responses(raw, instrument)
        rel = reliability.scale_reliability(cleaned, instrument)
        for scale, result in rel.items():
            self.assertGreater(result["cronbach_alpha"], 0.6, scale)


class TestAssociation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        instrument = questionnaire.demonstration_questionnaire()
        raw = survey_generator.generate_synthetic_survey(600, seed=5)
        cleaned, _ = cleaning.clean_responses(raw, instrument)
        scores = cleaning.scale_scores(cleaned, instrument)
        cls.analysis = pd.concat([cleaned, scores], axis=1)

    def test_chi_square_structure(self):
        result = association.chi_square_association(
            self.analysis, "holds_crypto", "lost_money_to_scam"
        )
        self.assertEqual(result["dof"], 1)
        self.assertTrue(0.0 <= result["cramers_v"] <= 1.0)
        self.assertEqual(result["n"], 600)

    def test_logistic_recovers_built_in_effects(self):
        result = association.logistic_association(
            self.analysis, "lost_money_to_scam",
            ["digital_financial_literacy", "holds_crypto",
             "experienced_scam_attempt"],
        )
        terms = result["terms"]
        # Generator: literacy protective (OR < 1), exposure harmful (OR > 1).
        self.assertLess(terms["digital_financial_literacy"]["odds_ratio"], 1.0)
        self.assertGreater(terms["experienced_scam_attempt"]["odds_ratio"], 1.0)
        for term in terms.values():
            self.assertLess(term["or_ci95_low"], term["odds_ratio"])
            self.assertGreater(term["or_ci95_high"], term["odds_ratio"])


class TestAnonymization(unittest.TestCase):
    def test_identifiers_dropped_and_age_generalised(self):
        instrument = questionnaire.demonstration_questionnaire()
        raw = survey_generator.generate_synthetic_survey(200, seed=9)
        published = anonymization.anonymize_for_publication(raw, instrument)
        self.assertNotIn("respondent_ref", published.columns)
        self.assertTrue(
            set(published["age_band"].dropna()) <= {"18-34", "35-54", "55+"}
        )

    def test_small_cell_suppression_and_k_anonymity(self):
        table = pd.DataFrame([[3, 40], [25, 2]])
        suppressed = anonymization.suppress_small_cells(table, min_cell=5)
        self.assertTrue(np.isnan(suppressed.iloc[0, 0]))
        self.assertEqual(suppressed.iloc[0, 1], 40)

        instrument = questionnaire.demonstration_questionnaire()
        raw = survey_generator.generate_synthetic_survey(400, seed=7)
        published = anonymization.anonymize_for_publication(raw, instrument)
        check = anonymization.k_anonymity_check(
            published, ["age_band", "education"]
        )
        self.assertGreaterEqual(check["min_class_size"], 1)

    def test_pseudonymise_is_deterministic_and_one_way(self):
        values = pd.Series(["R00001", "R00002", "R00001"])
        out = anonymization.pseudonymise(values, salt="test-salt")
        self.assertEqual(out.iloc[0], out.iloc[2])
        self.assertNotEqual(out.iloc[0], out.iloc[1])
        self.assertNotIn("R00001", out.iloc[0])


class TestBlockchainCosts(unittest.TestCase):
    def test_series_and_elasticity(self):
        series = blockchain_costs.generate_synthetic_fee_series(days=365, seed=2)
        self.assertEqual(len(series), 365)
        self.assertTrue((series["median_fee_usd"] > 0).all())
        model = blockchain_costs.fee_congestion_regression(series)
        # Generator elasticity is 1.35; estimate should be near it.
        self.assertAlmostEqual(model["elasticity"], 1.35, delta=0.25)
        self.assertGreater(model["r_squared"], 0.5)

    def test_decile_fees_increase_with_congestion(self):
        series = blockchain_costs.generate_synthetic_fee_series()
        deciles = blockchain_costs.fee_by_congestion_decile(series)
        self.assertEqual(len(deciles), 10)
        self.assertGreater(
            deciles["median_fee_usd"].iloc[-1], deciles["median_fee_usd"].iloc[0]
        )


if __name__ == "__main__":
    unittest.main()
