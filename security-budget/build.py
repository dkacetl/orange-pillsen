#!/usr/bin/env python3
"""Build the Security Budget page: inject the CSV data into src/template.html.

Usage:
    python3 build.py                       # writes index.html (standalone page)
    python3 build.py --artifact out.html   # also writes the fragment for a claude.ai Artifact publish

The template is an HTML fragment (no <html>/<head>/<body>); the standalone page gets a
doctype + head prepended here, an Artifact publish wraps the fragment itself.
"""
import argparse
import calendar
import csv
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "src" / "template.html"
VOLUME_CSV = ROOT / "data" / "btc-entity-adjusted-total-transfer-volume.csv"
MINER_CSV = ROOT / "data" / "btc-miner-revenue.csv"
OUT = ROOT / "index.html"
PLACEHOLDER = "/*DATA*/"

STANDALONE_HEAD = (
    '<!doctype html>\n<html lang="cs"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
    "<style>body{margin:0}</style>\n"
)


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def price(x):
    if x == "":
        return None
    v = float(x)
    return round(v, 4 if v < 1 else 2)


def build_data():
    vol = read_csv(VOLUME_CSV)
    miner = read_csv(MINER_CSV)
    dates = [r["date"] for r in vol]
    if dates != [r["date"] for r in miner]:
        sys.exit("CSV date columns differ: both files must cover the same days in the same order")
    parsed = [datetime.date.fromisoformat(d) for d in dates]
    gaps = [(a, b) for a, b in zip(parsed, parsed[1:]) if (b - a).days != 1]
    if gaps:
        sys.exit(f"Dates are not consecutive days (the page indexes by day offset): {gaps[:3]}")
    return {
        # day 0 as UTC epoch ms; day i = start + i * 86400000
        "start": calendar.timegm(parsed[0].timetuple()) * 1000,
        "v": [round(float(r["entity_adjusted_total_transfer_volume_btc"]), 1) for r in vol],
        "p": [price(r["btc_price_usd"]) for r in vol],
        "r": [round(float(r["total_miner_revenue_btc"]), 4) for r in miner],
        "s": [round(float(r["block_subsidy_btc"]), 4) for r in miner],
        "f": [round(float(r["transaction_fees_btc"]), 4) for r in miner],
    }


def check_script(fragment):
    """Syntax-check the inline page script with node, if node is installed."""
    if not shutil.which("node"):
        print("node not found, skipping script syntax check")
        return
    js = fragment.split('echarts.min.js"></script>\n<script>')[1].split("</script>")[0]
    res = subprocess.run(["node", "--check", "-"], input=js, text=True, capture_output=True)
    if res.returncode != 0:
        sys.exit("Page script has a syntax error:\n" + res.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact", type=Path, help="also write the bare fragment here (for an Artifact publish)")
    args = ap.parse_args()

    template = TEMPLATE.read_text()
    if template.count(PLACEHOLDER) != 1:
        sys.exit(f"{TEMPLATE} must contain {PLACEHOLDER} exactly once")
    data = build_data()
    fragment = template.replace(PLACEHOLDER, json.dumps(data, separators=(",", ":")))
    check_script(fragment)

    OUT.write_text(STANDALONE_HEAD + fragment)
    print(f"wrote {OUT} ({len(data['v'])} days, {OUT.stat().st_size // 1024} KB)")
    if args.artifact:
        args.artifact.write_text(fragment)
        print(f"wrote {args.artifact}")


if __name__ == "__main__":
    main()
