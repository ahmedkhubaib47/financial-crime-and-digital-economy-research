"""Downloaders and parsers for public aggregate data.

Three public sources are used, all free and keyless:

1. Blockchain.info Charts API (``api.blockchain.info/charts``) — daily
   Bitcoin total transaction fees (BTC), confirmed transaction counts,
   market price (USD) and mempool size (bytes).
2. mempool.space API (``mempool.space/api/v1/mining/blocks/fee-rates``) —
   historical per-block fee-rate percentiles (sat/vB), used as an
   independent cross-check on fee levels.
3. World Bank API v2 (``api.worldbank.org/v2``) — digital-adoption and
   financial-inclusion indicators for Pakistan and comparators.

Raw responses are cached under ``data/raw/`` (git-ignored) exactly as
received, so every analysis can be re-run offline from the cache and the
provenance of each number can be audited.  Parsers validate the payload
structure and raise ``ValueError`` on anything unexpected (for example an
HTML bot-check page returned with HTTP 200) rather than silently
producing empty frames.

The Blockchain.info charts endpoint is intermittently unavailable
(HTTP 502/503 observed during development); the downloader retries with
backoff and the analysis falls back to the cache.  If neither a download
nor a cache is available, callers must use the clearly labeled synthetic
series from :mod:`fincrime_research.blockchain_costs` and say so.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

USER_AGENT = (
    "financial-crime-and-digital-economy-research/1.0 "
    "(public-data analysis; github.com/ahmedkhubaib47)"
)

ACCESS_DATE = "2026-12-15"

# ---------------------------------------------------------------------------
# Source register: every external series, its URL and what it measures.
# ---------------------------------------------------------------------------

BLOCKCHAIN_CHARTS = {
    "transaction-fees": {
        "description": "Total value of all transaction fees paid to miners "
                       "per day, excluding coinbase block rewards.",
        "unit": "BTC/day",
    },
    "n-transactions": {
        "description": "Daily confirmed Bitcoin transactions.",
        "unit": "transactions/day",
    },
    "market-price": {
        "description": "Average USD market price across major bitcoin "
                       "exchanges.",
        "unit": "USD/BTC",
    },
    "mempool-size": {
        "description": "Aggregate size of transactions waiting to be "
                       "confirmed (congestion proxy).",
        "unit": "bytes",
    },
}

WORLD_BANK_INDICATORS = {
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "FX.OWN.TOTL.ZS": (
        "Account ownership at a financial institution or with a "
        "mobile-money-service provider (% of population ages 15+)"
    ),
    "IT.CEL.SETS.P2": "Mobile cellular subscriptions (per 100 people)",
    "IT.NET.SECR.P6": "Secure Internet servers (per 1 million people)",
}

WORLD_BANK_COUNTRIES = ["PAK", "IND", "BGD"]


def blockchain_chart_url(chart: str, timespan: str = "5years") -> str:
    return (f"https://api.blockchain.info/charts/{chart}"
            f"?timespan={timespan}&format=json")


def mempool_fee_rates_url(period: str = "3y") -> str:
    return f"https://mempool.space/api/v1/mining/blocks/fee-rates/{period}"


def world_bank_url(indicator: str, countries: list[str] | None = None,
                   date_range: str = "2000:2026") -> str:
    countries = countries or WORLD_BANK_COUNTRIES
    joined = ";".join(countries)
    return (f"https://api.worldbank.org/v2/country/{joined}"
            f"/indicator/{indicator}?format=json&per_page=500"
            f"&date={date_range}")


# ---------------------------------------------------------------------------
# Downloading with cache
# ---------------------------------------------------------------------------

def fetch_json(url: str, retries: int = 5, timeout: float = 40.0,
               backoff_seconds: float = 4.0) -> object:
    """GET ``url`` and parse JSON, retrying transient HTTP failures.

    Raises ``RuntimeError`` after exhausting retries, and ``ValueError``
    if the body is not JSON (e.g. an HTML error/bot-check page).
    """
    last_error: Exception | None = None
    for attempt in range(retries):
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT,
                          "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                body = resp.read()
            return json.loads(body.decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError,
                TimeoutError, ConnectionError) as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(backoff_seconds * (attempt + 1))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(
                f"Response from {url} was not valid JSON "
                f"(possible bot-check/error page): {exc}") from exc
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def cache_path(raw_dir: Path, name: str) -> Path:
    return Path(raw_dir) / f"{name}.json"


def download_to_cache(url: str, raw_dir: Path, name: str,
                      retries: int = 5) -> tuple[object, dict]:
    """Download ``url``, cache the raw payload, return (payload, record).

    The record documents provenance: source URL, access date and cache
    file.  On download failure the exception propagates so the caller can
    decide between cache and the labeled synthetic fallback.
    """
    payload = fetch_json(url, retries=retries)
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = cache_path(raw_dir, name)
    path.write_text(json.dumps(payload), encoding="utf-8")
    record = {
        "name": name,
        "url": url,
        "accessed": ACCESS_DATE,
        "cache_file": str(path.name),
        "downloaded_utc": datetime.now(timezone.utc).isoformat(),
    }
    return payload, record


def load_cached(raw_dir: Path, name: str) -> object | None:
    """Return the cached payload for ``name`` or ``None`` if absent."""
    path = cache_path(raw_dir, name)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Parsers (pure functions of the payload; unit-tested on fixtures)
# ---------------------------------------------------------------------------

def parse_blockchain_chart(payload: object, chart: str) -> pd.DataFrame:
    """Parse a Blockchain.info charts payload into a dated series.

    Returns a frame with columns ``timestamp`` (UTC), ``date`` and
    ``value``.  Raises ``ValueError`` on malformed payloads.
    """
    if not isinstance(payload, dict):
        raise ValueError(f"{chart}: payload is not a JSON object")
    if payload.get("status") != "ok":
        raise ValueError(
            f"{chart}: API status is {payload.get('status')!r}, not 'ok'")
    values = payload.get("values")
    if not isinstance(values, list) or not values:
        raise ValueError(f"{chart}: payload has no 'values' list")
    frame = pd.DataFrame(values)
    if not {"x", "y"} <= set(frame.columns):
        raise ValueError(f"{chart}: values lack x/y fields")
    frame = frame.rename(columns={"x": "timestamp", "y": "value"})
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="s",
                                        utc=True)
    frame["date"] = frame["timestamp"].dt.date
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    frame = (frame[["timestamp", "date", "value"]]
             .sort_values("timestamp")
             .drop_duplicates(subset="timestamp", keep="last")
             .reset_index(drop=True))
    if frame["value"].isna().any():
        raise ValueError(f"{chart}: series contains missing values")
    return frame


def parse_mempool_fee_rates(payload: object) -> pd.DataFrame:
    """Parse mempool.space historical fee-rate percentiles.

    Each record averages fee rates over a window of blocks; ``avgFee_50``
    is the median fee rate in sat/vB.  Returns ``timestamp`` (UTC),
    ``date`` and percentile columns renamed ``fee_rate_p10`` etc.
    """
    if not isinstance(payload, list) or not payload:
        raise ValueError("mempool fee-rates: payload is not a non-empty list")
    frame = pd.DataFrame(payload)
    required = {"timestamp", "avgFee_10", "avgFee_50", "avgFee_90"}
    if not required <= set(frame.columns):
        raise ValueError(
            f"mempool fee-rates: missing fields {required - set(frame.columns)}")
    rename = {f"avgFee_{p}": f"fee_rate_p{p}" for p in (0, 10, 25, 50, 75, 90, 100)
              if f"avgFee_{p}" in frame.columns}
    frame = frame.rename(columns=rename)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="s",
                                        utc=True)
    frame["date"] = frame["timestamp"].dt.date
    keep = ["timestamp", "date"] + sorted(rename.values())
    frame = (frame[keep].sort_values("timestamp")
             .drop_duplicates(subset="timestamp", keep="last")
             .reset_index(drop=True))
    for col in rename.values():
        frame[col] = pd.to_numeric(frame[col], errors="raise")
    return frame


def parse_world_bank(payload: object, indicator: str) -> pd.DataFrame:
    """Parse a World Bank API v2 payload into tidy rows.

    Keeps null observations (value = NaN) so gaps are explicit rather
    than silently dropped; callers decide how to treat them.  Raises
    ``ValueError`` on malformed payloads.
    """
    if not isinstance(payload, list) or len(payload) != 2:
        raise ValueError(f"{indicator}: payload is not [meta, rows]")
    meta, rows = payload
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{indicator}: no observation rows")
    records = []
    for row in rows:
        try:
            records.append({
                "country_code": row["countryiso3code"],
                "country": row["country"]["value"],
                "indicator_code": row["indicator"]["id"],
                "indicator": row["indicator"]["value"],
                "year": int(row["date"]),
                "value": (np.nan if row["value"] is None
                          else float(row["value"])),
            })
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{indicator}: malformed row {row!r}") from exc
    frame = pd.DataFrame(records)
    if set(frame["indicator_code"]) != {indicator}:
        raise ValueError(
            f"{indicator}: payload contains "
            f"{sorted(set(frame['indicator_code']))}")
    return (frame.sort_values(["country_code", "year"])
            .reset_index(drop=True))


def validate_daily_series(frame: pd.DataFrame, name: str,
                          min_rows: int = 300) -> dict:
    """Basic integrity checks for a daily series; returns a report dict."""
    dates = pd.to_datetime(frame["date"])
    report = {
        "series": name,
        "rows": int(len(frame)),
        "start": str(dates.min().date()),
        "end": str(dates.max().date()),
        "duplicate_dates": int(dates.duplicated().sum()),
        "missing_values": int(frame["value"].isna().sum()),
        "non_positive_values": int((frame["value"] <= 0).sum()),
    }
    if len(frame) < min_rows:
        raise ValueError(f"{name}: only {len(frame)} rows (< {min_rows})")
    if report["duplicate_dates"]:
        raise ValueError(f"{name}: duplicate dates present")
    return report
