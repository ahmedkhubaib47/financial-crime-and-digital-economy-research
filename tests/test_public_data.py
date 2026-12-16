"""Tests for public-data modules (parsers, estimators, cited tables).

Parser tests run on small inline fixtures shaped like the real API
responses; estimator tests recover known parameters from synthetic
series with autocorrelation, which is exactly where HAC/block-bootstrap
inference matters.  No network access is required.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fincrime_research import (  # noqa: E402
    digital_adoption, fee_market, ic3, public_data,
)


def blockchain_fixture(values=(10.0, 12.0, 11.0)):
    base = 1_700_000_000
    return {"status": "ok", "name": "fixture", "unit": "BTC",
            "values": [{"x": base + 86_400 * i, "y": v}
                       for i, v in enumerate(values)]}


class TestParsers(unittest.TestCase):
    def test_blockchain_chart_parsing(self):
        frame = public_data.parse_blockchain_chart(
            blockchain_fixture(), "transaction-fees")
        self.assertEqual(list(frame["value"]), [10.0, 12.0, 11.0])
        self.assertEqual(len(frame), 3)

    def test_blockchain_chart_rejects_error_payloads(self):
        with self.assertRaises(ValueError):
            public_data.parse_blockchain_chart(
                {"status": "not-found", "error": None}, "x")
        with self.assertRaises(ValueError):
            public_data.parse_blockchain_chart("<html>bot check</html>", "x")
        with self.assertRaises(ValueError):
            public_data.parse_blockchain_chart(
                {"status": "ok", "values": []}, "x")

    def test_mempool_fee_rates_parsing(self):
        payload = [{"avgHeight": 1, "timestamp": 1_700_000_000,
                    "avgFee_0": 1, "avgFee_10": 2, "avgFee_25": 3,
                    "avgFee_50": 4, "avgFee_75": 5, "avgFee_90": 6,
                    "avgFee_100": 50}]
        frame = public_data.parse_mempool_fee_rates(payload)
        self.assertEqual(frame.loc[0, "fee_rate_p50"], 4)
        with self.assertRaises(ValueError):
            public_data.parse_mempool_fee_rates([{"timestamp": 1}])
        with self.assertRaises(ValueError):
            public_data.parse_mempool_fee_rates([])

    def test_world_bank_parsing_keeps_gaps_explicit(self):
        payload = [{"page": 1, "pages": 1, "total": 2}, [
            {"indicator": {"id": "IT.NET.USER.ZS", "value": "Internet"},
             "country": {"id": "PK", "value": "Pakistan"},
             "countryiso3code": "PAK", "date": "2024", "value": 57.253},
            {"indicator": {"id": "IT.NET.USER.ZS", "value": "Internet"},
             "country": {"id": "PK", "value": "Pakistan"},
             "countryiso3code": "PAK", "date": "2023", "value": None},
        ]]
        frame = public_data.parse_world_bank(payload, "IT.NET.USER.ZS")
        self.assertEqual(len(frame), 2)
        self.assertTrue(np.isnan(frame.loc[frame["year"] == 2023,
                                           "value"]).all())
        with self.assertRaises(ValueError):
            public_data.parse_world_bank(payload, "FX.OWN.TOTL.ZS")
        with self.assertRaises(ValueError):
            public_data.parse_world_bank({"not": "a list"}, "IT.NET.USER.ZS")

    def test_validate_daily_series(self):
        frame = public_data.parse_blockchain_chart(
            blockchain_fixture(tuple(range(1, 401))), "x")
        report = public_data.validate_daily_series(frame, "x")
        self.assertEqual(report["rows"], 400)
        with self.assertRaises(ValueError):
            public_data.validate_daily_series(frame.head(10), "x")


class TestFeePanel(unittest.TestCase):
    def _panel(self):
        days = 400
        fees = public_data.parse_blockchain_chart(
            blockchain_fixture(tuple(np.full(days, 20.0))), "fees")
        txs = public_data.parse_blockchain_chart(
            blockchain_fixture(tuple(np.full(days, 200_000.0))), "txs")
        price = public_data.parse_blockchain_chart(
            blockchain_fixture(tuple(np.full(days, 50_000.0))), "price")
        return fee_market.build_daily_panel(fees, txs, price)

    def test_fee_per_tx_derivation(self):
        panel = self._panel()
        # 20 BTC * $50,000 / 200,000 tx = $5 per transaction.
        self.assertTrue(np.allclose(panel["fee_per_tx_usd"], 5.0))
        self.assertTrue(np.allclose(panel["fee_per_tx_btc"], 0.0001))

    def test_non_positive_inputs_rejected(self):
        fees = public_data.parse_blockchain_chart(
            blockchain_fixture((20.0, 0.0, 20.0)), "fees")
        txs = public_data.parse_blockchain_chart(
            blockchain_fixture((1.0, 1.0, 1.0)), "txs")
        price = public_data.parse_blockchain_chart(
            blockchain_fixture((1.0, 1.0, 1.0)), "price")
        with self.assertRaises(ValueError):
            fee_market.build_daily_panel(fees, txs, price)

    def test_spike_episodes_merging(self):
        dates = pd.date_range("2024-01-01", periods=200, freq="D")
        fee = np.ones(200)
        fee[50:55] = 20.0
        fee[60:63] = 30.0   # within 14-day gap: same episode
        fee[150:153] = 25.0  # separate episode
        panel = pd.DataFrame({"date": dates, "fee_per_tx_usd": fee})
        episodes = fee_market.spike_episodes(panel)
        self.assertEqual(len(episodes), 2)
        self.assertEqual(episodes[0]["peak_fee"], 30.0)


class TestElasticityEstimator(unittest.TestCase):
    def test_recovers_known_elasticity_with_autocorrelated_errors(self):
        rng = np.random.default_rng(42)
        n = 1500
        log_proxy = np.zeros(n)
        for t in range(1, n):  # persistent but stationary congestion proxy
            log_proxy[t] = 0.95 * log_proxy[t - 1] + rng.normal(0, 0.3)
        log_proxy += 10
        errors = np.zeros(n)
        for t in range(1, n):  # AR(1) errors: classical SEs too small
            errors[t] = 0.8 * errors[t - 1] + rng.normal(0, 0.2)
        log_fee = -3.0 + 0.6 * log_proxy + errors
        result = fee_market.ols_hac(log_fee, log_proxy)
        self.assertAlmostEqual(result["slope"], 0.6, delta=0.08)
        self.assertGreater(result["slope_se_hac"],
                           result["slope_se_classical"])
        boot = fee_market.block_bootstrap_slope(
            log_fee, log_proxy, reps=300, seed=1)
        self.assertLess(boot["ci95_low"], 0.6)
        self.assertGreater(boot["ci95_high"], 0.6)

    def test_elasticity_regression_on_panel(self):
        rng = np.random.default_rng(7)
        n = 800
        log_mempool = 3 + np.cumsum(rng.normal(0, 0.03, n))
        panel = pd.DataFrame({
            "date": pd.date_range("2023-01-01", periods=n, freq="D"),
            "fee_per_tx_usd": np.exp(-1 + 0.4 * log_mempool
                                     + rng.normal(0, 0.15, n)),
            "mempool_mb": np.exp(log_mempool),
        })
        result = fee_market.elasticity_regression(
            panel, "fee_per_tx_usd", "mempool_mb", "levels",
            bootstrap_reps=200)
        self.assertAlmostEqual(result["slope"], 0.4, delta=0.06)
        self.assertIn("not a causal", result["interpretation"])
        with self.assertRaises(ValueError):
            fee_market.elasticity_regression(
                panel, "fee_per_tx_usd", "mempool_mb", "bogus")


class TestIc3Table(unittest.TestCase):
    def test_every_row_is_cited(self):
        table = ic3.ic3_table()
        self.assertTrue(table["source_url"].str.startswith(
            "https://www.ic3.gov/").all())
        self.assertTrue((table["accessed"] == "2026-12-15").all())
        self.assertTrue(table["value"].gt(0).all())

    def test_descriptor_sums_match_published_headlines(self):
        wide = ic3.ic3_wide().set_index("year")
        # 2023 headline: 69,468 complaints; losses "more than $5.6bn"
        # with a published 45% increase over 2022.
        self.assertEqual(wide.loc[2023, "crypto_complaints"], 69_468)
        growth = (wide.loc[2023, "crypto_losses"]
                  / wide.loc[2022, "crypto_losses"] - 1)
        self.assertAlmostEqual(growth, 0.45, delta=0.01)
        # 2024 headline: +66% losses; 2025: +22% losses, +21% complaints,
        # $62,604 average loss.
        self.assertAlmostEqual(
            wide.loc[2024, "crypto_losses"]
            / wide.loc[2023, "crypto_losses"] - 1, 0.66, delta=0.01)
        self.assertAlmostEqual(
            wide.loc[2025, "avg_loss_per_crypto_complaint"], 62_604,
            delta=1.0)

    def test_trend_summary_structure(self):
        summary = ic3.ic3_trend_summary()
        self.assertEqual(summary["years"], [2022, 2025])
        self.assertGreater(summary["crypto_losses_cagr"], 0.3)
        self.assertTrue(summary["caveats"])


class TestDigitalAdoption(unittest.TestCase):
    def _tidy(self):
        rows = []
        for country, values in (("PAK", [(2011, 10.0), (2024, 27.0)]),
                                ("IND", [(2011, 35.0), (2024, 89.0)])):
            for year, value in values:
                rows.append({
                    "country_code": country, "country": country,
                    "indicator_code": "FX.OWN.TOTL.ZS",
                    "indicator": "Account ownership",
                    "year": year, "value": value})
        return pd.DataFrame(rows)

    def test_summary_and_findex_change(self):
        tidy = self._tidy()
        summary = digital_adoption.adoption_summary(tidy)
        info = summary["FX.OWN.TOTL.ZS"]
        self.assertEqual(info["pakistan_latest"]["value"], 27.0)
        self.assertIn(2015, info["missing_years_in_span"])
        change = digital_adoption.findex_change(tidy, "PAK")
        self.assertAlmostEqual(change["change_pp_first_to_last"], 17.0)


if __name__ == "__main__":
    unittest.main()
