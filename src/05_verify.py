"""Step 5. Recompute the common-period trends by a second route and compare.

Uses only the Python standard library: no pandas, no scipy and no function from
the other scripts. The Mann-Kendall p-value comes from the exact distribution of
the statistic (counting permutations), so it needs a series without ties.
"""
import csv
from collections import defaultdict
from datetime import date
from itertools import combinations
from math import comb, factorial
from pathlib import Path
from statistics import fmean, median

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with open(ROOT / path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def exact_p(s, n):
    """Two-sided probability of a statistic at least as extreme as s, with no trend."""
    counts = [1]                       # permutations of 1 item, by number of inversions
    for k in range(2, n + 1):
        new = [0] * (len(counts) + k - 1)
        for i, c in enumerate(counts):
            for j in range(k):
                new[i + j] += c
        counts = new
    pairs = comb(n, 2)
    return sum(c for inv, c in enumerate(counts) if abs(pairs - 2 * inv) >= abs(s)) / factorial(n)


days = defaultdict(list)
for r in rows("data/daily_levels.csv"):
    d = date.fromisoformat(r["time"])
    days[r["site_id"], d.year, d.month].append(float(r["value"]) * 0.3048)

years = defaultdict(list)
for (site, y, m), values in days.items():
    if len(values) >= 20:
        years[site, y + 1 if m >= 10 else y].append(fmean(values))

worst = 0.0
for r in rows("results/trends.csv"):
    if r["period"] != "common":
        continue
    series = sorted((wy, fmean(v)) for (site, wy), v in years.items()
                    if site == r["site_id"] and 2015 <= wy <= 2026 and len(v) >= 10)
    pairs = list(combinations(series, 2))
    slope = 100 * median((b[1] - a[1]) / (b[0] - a[0]) for a, b in pairs)
    s = sum((b[1] > a[1]) - (b[1] < a[1]) for a, b in pairs)
    p = exact_p(s, len(series))
    gap = max(abs(slope - float(r["slope_cm_per_yr"])), abs(p - float(r["p_value"])))
    worst = max(worst, gap)
    print(f"{r['site_id']}  slope {slope:8.3f} cm/yr  p {p:.4f}  largest difference {gap:.5f}")

assert worst < 0.001, "the two routes disagree"
print("Both routes agree.")
