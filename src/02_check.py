"""Step 2. Check the series and decide, with written rules, which wells to analyse.

Reads data/, writes results/screening.csv. Nothing is deleted from the data.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIRST_YEAR, LAST_YEAR = 2015, 2026   # common period, in water years (Oct to Sep)
MIN_DAYS = 20        # days with data for a month to count
MIN_MONTHS = 10      # valid months for a water year to count
MIN_YEARS = 10       # valid water years, out of 12, for a well to be analysed
JUMP_FT = 5.0        # day-to-day change that is unlikely in an unpumped well ...
MAX_JUMP_SHARE = 0.01    # ... if it happens on more than 1 % of the days
MIN_DEPTH_FT = 50.0  # shallower wells may tap the surficial aquifer instead


def load():
    wells = pd.read_csv(ROOT / "data" / "wells.csv")
    daily = pd.read_csv(ROOT / "data" / "daily_levels.csv", parse_dates=["time"],
                        dtype={"qualifier": str})
    # Stop if the downloaded table breaks an assumption used later on.
    assert set(daily["unit_of_measure"]) == {"ft"}, "unexpected unit"
    assert set(wells["daily_statistic"]) == {"Max"}, "mixed daily statistics"
    assert not daily.duplicated(["site_id", "time"]).any(), "duplicated days"
    assert daily["value"].notna().all(), "missing values"
    return wells, daily


def monthly_means(daily):
    """Mean of the daily values, in feet, for the months with enough days."""
    d = daily.assign(month=daily["time"].dt.to_period("M"))
    m = d.groupby(["site_id", "month"])["value"].agg(["mean", "size"]).reset_index()
    m = m[m["size"] >= MIN_DAYS].rename(columns={"mean": "level_ft"})
    m["water_year"] = m["month"].dt.year + (m["month"].dt.month >= 10)
    return m


def valid_years(monthly):
    n = monthly.groupby(["site_id", "water_year"]).size()
    return n[n >= MIN_MONTHS].reset_index()[["site_id", "water_year"]]


def screen(wells, daily):
    years = valid_years(monthly_means(daily))
    rows = []
    for well in wells.itertuples():
        d = daily[daily["site_id"] == well.site_id].set_index("time")["value"]
        period = d[f"{FIRST_YEAR - 1}-10-01":f"{LAST_YEAR}-09-30"]
        steps = period.asfreq("D").diff().abs().dropna()
        share = (steps > JUMP_FT).mean()
        n = years.query("site_id == @well.site_id and @FIRST_YEAR <= water_year <= @LAST_YEAR")
        reasons = []
        if share > MAX_JUMP_SHARE:
            reasons.append("frequent large daily jumps, consistent with pumping")
        if len(n) < MIN_YEARS:
            reasons.append(f"only {len(n)} valid water years")
        if well.depth_ft < MIN_DEPTH_FT:
            reasons.append("shallow well, named as surficial")
        rows.append({"site_id": well.site_id, "name": well.name, "datum": well.datum,
                     "depth_ft": well.depth_ft, "first_day": d.index.min().date(),
                     "days_in_period": len(period), "valid_water_years": len(n),
                     "jump_share_percent": round(100 * share, 2),
                     "provisional_days": int((daily.loc[daily["site_id"] == well.site_id,
                                              "approval_status"] == "Provisional").sum()),
                     "analysed": not reasons, "reason": "; ".join(reasons)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    wells, daily = load()
    table = screen(wells, daily)
    (ROOT / "results").mkdir(exist_ok=True)
    table.to_csv(ROOT / "results" / "screening.csv", index=False)
    print(table.drop(columns=["name", "depth_ft"]).to_string(index=False))
