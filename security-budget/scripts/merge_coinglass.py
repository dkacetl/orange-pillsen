#!/usr/bin/env python3
"""Turn the four per-metric CSVs from coinglass-export.js into the two files in data/.

Usage:
    python3 scripts/merge_coinglass.py ~/Downloads

Expects in that directory (names = CoinGlass page slugs):
    bitcoin-entity-adjusted-total-transfer-volume.csv   "Entity-Adjusted Total Transfer Volume" [BTC], "30D MA", "BTC price" [USD]
    bitcoin-daily-miner-revenue.csv                     "Total Miner Revenue" [BTC]
    bitcoin-miner-block-reward-revenue.csv              "Miner Block Reward Revenue" [BTC]
    bitcoin-total-transaction-fees.csv                  "Total Transaction Fees" [sats]
"""
import csv
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def load(directory, slug, column):
    with open(directory / f"{slug}.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    if column not in rows[0]:
        sys.exit(f"{slug}.csv has no column {column!r} (has {list(rows[0])}) - did CoinGlass rename the series?")
    return {r["date"]: r for r in rows}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).expanduser()
    vol = load(src, "bitcoin-entity-adjusted-total-transfer-volume", "Entity-Adjusted Total Transfer Volume")
    tot = load(src, "bitcoin-daily-miner-revenue", "Total Miner Revenue")
    sub = load(src, "bitcoin-miner-block-reward-revenue", "Miner Block Reward Revenue")
    fee = load(src, "bitcoin-total-transaction-fees", "Total Transaction Fees")

    dates = sorted(set(vol) & set(tot) & set(sub) & set(fee))
    dropped = len(set(vol) | set(tot) | set(sub) | set(fee)) - len(dates)
    if dropped:
        print(f"warning: {dropped} days are missing in at least one file and were dropped")

    with open(DATA / "btc-entity-adjusted-total-transfer-volume.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "entity_adjusted_total_transfer_volume_btc", "ma30d", "btc_price_usd"])
        for d in dates:
            r = vol[d]
            w.writerow([d, r["Entity-Adjusted Total Transfer Volume"], r.get("30D MA", ""), r.get("BTC price", "")])

    worst = 0.0
    with open(DATA / "btc-miner-revenue.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "total_miner_revenue_btc", "block_subsidy_btc", "transaction_fees_btc",
                    "btc_price_usd", "total_miner_revenue_usd"])
        for d in dates:
            t = float(tot[d]["Total Miner Revenue"])
            s = float(sub[d]["Miner Block Reward Revenue"])
            fees_btc = float(fee[d]["Total Transaction Fees"]) / 1e8
            worst = max(worst, abs(t - s - fees_btc))
            p = vol[d].get("BTC price", "")
            w.writerow([d, t, s, fees_btc, p, t * float(p) if p else ""])

    print(f"wrote {len(dates)} days ({dates[0]} .. {dates[-1]}) to {DATA}")
    print(f"max |total - subsidy - fees| = {worst:.3g} BTC (should be ~0)")


if __name__ == "__main__":
    main()
