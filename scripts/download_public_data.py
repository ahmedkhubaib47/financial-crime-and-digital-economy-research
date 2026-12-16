"""Download public aggregate data into ``data/raw/`` (git-ignored cache).

Sources (all free, keyless):
- Blockchain.info Charts API: daily Bitcoin total fees, transaction
  counts, market price, mempool size (5-year window; mempool size falls
  back to a 2-year window if the 5-year request keeps failing).
- mempool.space API: historical fee-rate percentiles (3-year window).
- World Bank API v2: digital-adoption indicators for PAK/IND/BGD.

The Blockchain.info endpoint intermittently returns HTTP 502/503;
downloads retry with backoff.  A JSON manifest with source URLs and the
access date is written next to the cache.  Existing cache files are
kept unless ``--force`` is given.

Usage:
    python scripts/download_public_data.py [--force]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fincrime_research import public_data  # noqa: E402

RAW_DIR = REPO_ROOT / "data" / "raw"


def jobs() -> list[tuple[str, str, str | None]]:
    """(cache name, url, fallback url) for every download."""
    out: list[tuple[str, str, str | None]] = []
    for chart in ("transaction-fees", "n-transactions", "market-price"):
        out.append((f"blockchain_{chart}_5years",
                    public_data.blockchain_chart_url(chart, "5years"), None))
    out.append(("blockchain_mempool-size",
                public_data.blockchain_chart_url("mempool-size", "5years"),
                public_data.blockchain_chart_url("mempool-size", "2years")))
    out.append(("mempool_fee_rates_3y",
                public_data.mempool_fee_rates_url("3y"), None))
    for indicator in public_data.WORLD_BANK_INDICATORS:
        out.append((f"worldbank_{indicator}",
                    public_data.world_bank_url(indicator), None))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true",
                        help="re-download even if cached")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW_DIR / "manifest.json"
    manifest: dict = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    failures = []
    for name, url, fallback_url in jobs():
        cached = public_data.load_cached(RAW_DIR, name)
        if cached is not None and not args.force:
            print(f"cached   {name}")
            continue
        try:
            _, record = public_data.download_to_cache(url, RAW_DIR, name)
            manifest[name] = record
            print(f"downloaded {name} <- {url}")
        except Exception as exc:  # noqa: BLE001 - reported, then fallback
            print(f"FAILED   {name}: {exc}")
            if fallback_url:
                try:
                    _, record = public_data.download_to_cache(
                        fallback_url, RAW_DIR, name)
                    record["note"] = f"primary URL failed ({exc}); " \
                                     "fallback window used"
                    manifest[name] = record
                    print(f"downloaded {name} <- {fallback_url} (fallback)")
                    continue
                except Exception as exc2:  # noqa: BLE001
                    print(f"FAILED   {name} fallback: {exc2}")
            failures.append(name)

    manifest_path.write_text(json.dumps(manifest, indent=2),
                             encoding="utf-8")
    if failures:
        print(f"\n{len(failures)} download(s) failed: {failures}. "
              "Analysis will use any existing cache, otherwise the "
              "labeled synthetic fallback.")
        return 1
    print("\nAll public data cached in data/raw/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
