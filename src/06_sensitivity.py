"""Step 6. Does the common-period trend survive reasonable changes in the choices?

Writes results/sensitivity.csv: slope in cm/yr, one column per variant.
"""
import importlib
from pathlib import Path

import pandas as pd
from scipy.stats import theilslopes

check = importlib.import_module("02_check")
ROOT = Path(__file__).resolve().parents[1]


def slopes(daily, first=2015, last=2026, min_days=20, min_months=10):
    check.MIN_DAYS, check.MIN_MONTHS = min_days, min_months
    monthly = check.monthly_means(daily)
    annual = (monthly.merge(check.valid_years(monthly), on=["site_id", "water_year"])
                     .groupby(["site_id", "water_year"])["level_ft"].mean().reset_index())
    annual = annual[annual["water_year"].between(first, last)]
    out = {}
    for site, a in annual.groupby("site_id"):
        slope, _, low, high = theilslopes(a["level_ft"] * 30.48, a["water_year"], 0.95)
        out[site] = f"{slope:.1f}" + ("*" if low * high > 0 else "")
    return out


if __name__ == "__main__":
    _, daily = check.load()
    screening = pd.read_csv(ROOT / "results" / "screening.csv")
    daily = daily[daily["site_id"].isin(screening.loc[screening["analysed"], "site_id"])]
    table = pd.DataFrame({
        "as_published": slopes(daily),
        "without_2026": slopes(daily, last=2025),
        "without_2015": slopes(daily, first=2016),
        "months_with_25_days": slopes(daily, min_days=25),
        "years_with_12_months": slopes(daily, min_months=12)})
    table.index.name = "site_id"
    table.to_csv(ROOT / "results" / "sensitivity.csv")
    print(table.to_string())
    print("* the 95 % interval excludes zero")
