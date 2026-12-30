"""Step 3. Annual levels, seasonal range and trend of each analysed well.

Reads data/ and results/screening.csv; writes results/monthly_levels.csv,
results/annual_levels.csv and results/trends.csv. Levels in metres.
"""
import importlib
from pathlib import Path

import pandas as pd
from scipy.stats import kendalltau, theilslopes

check = importlib.import_module("02_check")
ROOT = Path(__file__).resolve().parents[1]
FT = 0.3048          # metres in one international foot


def trend(annual):
    """Theil-Sen slope with 95 % interval, and the Mann-Kendall test."""
    slope, _, low, high = theilslopes(annual["level_m"], annual["water_year"], 0.95)
    tau, p = kendalltau(annual["water_year"], annual["level_m"])
    return {"first": annual["water_year"].min(), "last": annual["water_year"].max(),
            "years": len(annual), "slope_cm_per_yr": 100 * slope,
            "low_95": 100 * low, "high_95": 100 * high, "kendall_tau": tau, "p_value": p}


def holm(p):
    """Holm-adjusted p-values: rank them, multiply by the tests left, keep the order."""
    ranked = p.sort_values()
    left = range(len(p), 0, -1)
    return (ranked * list(left)).cummax().clip(upper=1).reindex(p.index)


if __name__ == "__main__":
    wells, daily = check.load()
    screening = pd.read_csv(ROOT / "results" / "screening.csv")
    chosen = screening.loc[screening["analysed"], "site_id"]

    monthly = check.monthly_means(daily[daily["site_id"].isin(chosen)])
    monthly["level_m"] = monthly["level_ft"] * FT
    monthly = monthly.merge(check.valid_years(monthly), on=["site_id", "water_year"])
    annual = (monthly.groupby(["site_id", "water_year"])["level_m"]
                     .agg(level_m="mean", low="min", high="max", months="size").reset_index())
    annual["range_m"] = annual["high"] - annual["low"]

    rows = []
    for site_id, a in annual.groupby("site_id"):
        common = a[a["water_year"].between(check.FIRST_YEAR, check.LAST_YEAR)]
        rows.append({"site_id": site_id, "period": "common", **trend(common),
                     "median_seasonal_range_m": common["range_m"].median()})
        rows.append({"site_id": site_id, "period": "full record", **trend(a),
                     "median_seasonal_range_m": a["range_m"].median()})
    trends = pd.DataFrame(rows).sort_values(["period", "site_id"])
    # Several wells are tested at once, so also give p-values adjusted by Holm's method.
    trends["p_holm"] = trends.groupby("period")["p_value"].transform(holm)

    out = ROOT / "results"
    monthly[["site_id", "month", "water_year", "size", "level_m"]].rename(
        columns={"size": "days"}).to_csv(out / "monthly_levels.csv", index=False,
                                         float_format="%.4f")
    annual[["site_id", "water_year", "months", "level_m", "range_m"]].to_csv(
        out / "annual_levels.csv", index=False, float_format="%.4f")
    trends.to_csv(out / "trends.csv", index=False, float_format="%.4f")
    print(trends.round(3).to_string(index=False))
