"""Step 4. Draw the map of the wells and the panels with the series."""
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, INK, SOFT, GRID, LAND = ("#2a78d6", "#eb6834", "#1f1f1d", "#5f5e5a",
                                       "#e3e2dd", "#f1f0eb")
SHORT = {"USGS-272127082323801": "Sarasota 23rd St", "USGS-272129082330202": "Sarasota Hickory Ave",
         "USGS-272356082181302": "Verna 1A", "USGS-272404082161701": "Verna 0-1",
         "USGS-281448082301801": "Bexley 2", "USGS-282202081384601": "Lake Oliver",
         "USGS-282434081283102": "Sea World Drive", "USGS-282528081340901": "Bay Lake",
         "USGS-283154082313701": "Weeki Wachee", "USGS-291100082010003": "CE-76 (Ocala)",
         "USGS-292921082583285": "Manatee Springs", "USGS-295850082140301": "Starke"}
# Label position on the map, in points from the well: x, y, horizontal alignment.
LABEL = {"USGS-272127082323801": (-14, 12, "right"), "USGS-272129082330202": (-14, -14, "right"),
         "USGS-272356082181302": (-6, 26, "center"), "USGS-272404082161701": (16, -6, "left"),
         "USGS-281448082301801": (14, 0, "left"), "USGS-282202081384601": (-4, -24, "center"),
         "USGS-282434081283102": (14, -14, "left"), "USGS-282528081340901": (10, 16, "left"),
         "USGS-283154082313701": (-14, 6, "right"), "USGS-291100082010003": (14, 0, "left"),
         "USGS-292921082583285": (-6, 14, "center"), "USGS-295850082140301": (14, 0, "left")}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
                     "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
                     "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT})


def signed(x):
    """Rounded number with its sign; zero has none."""
    n = round(x)
    return "0" if n == 0 else f"{n:+d}".replace("-", "\u2212")


def draw_map(wells, screening, trends):
    fig, ax = plt.subplots(figsize=(7, 8))
    gpd.read_file(ROOT / "data" / "florida.geojson").plot(ax=ax, color=LAND, edgecolor="#b9b8b2", lw=0.8)
    table = wells.merge(screening[["site_id", "analysed"]], on="site_id")
    for used, style in ((True, dict(c=BLUE, marker="o", s=70)),
                        (False, dict(c=SOFT, marker="x", s=45, lw=1.8))):
        part = table[table["analysed"] == used]
        if used:
            style |= dict(edgecolors="white", linewidths=1.5)
        ax.scatter(part["lon"], part["lat"], zorder=3, **style,
                   label="Analysed" if used else "Not analysed (see table)")
    trends = trends.set_index("site_id")
    for w in table.itertuples():
        text = SHORT[w.site_id]
        if w.analysed:
            t = trends.loc[w.site_id]
            star = "*" if t["low_95"] * t["high_95"] > 0 else ""
            text += f"\n{signed(t['slope_cm_per_yr'])} cm/yr{star}"
        dx, dy, ha = LABEL[w.site_id]
        ax.annotate(text, (w.lon, w.lat), xytext=(dx, dy), textcoords="offset points", ha=ha,
                    va="center", fontsize=9, color=INK if w.analysed else SOFT,
                    arrowprops=dict(arrowstyle="-", color="#a3a29c", lw=0.7, shrinkB=4))
    ax.set(xlim=(-83.75, -80.7), ylim=(26.95, 30.45))
    ax.set_aspect(1 / np.cos(np.radians(28.7)))
    ax.set_xticks([-83, -82, -81], ["83\u00b0W", "82\u00b0W", "81\u00b0W"])
    ax.set_yticks([27, 28, 29, 30], ["27\u00b0N", "28\u00b0N", "29\u00b0N", "30\u00b0N"])
    km = 1 / (111.32 * np.cos(np.radians(27.15)))       # degrees of longitude in 1 km
    ax.plot([-83.6, -83.6 + 50 * km], [27.12, 27.12], color=INK, lw=2)
    ax.text(-83.6 + 25 * km, 27.17, "50 km", ha="center", fontsize=9)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ax.text(0.985, 0.095, "* 95% interval excludes zero", transform=ax.transAxes, ha="right",
            fontsize=9)
    fig.suptitle("Trend in well water level, water years 2015\u20132026", x=0.02, ha="left",
                 fontsize=13, fontweight="bold")
    ax.set_title("Floridan aquifer system, Florida. Theil\u2013Sen slope of the annual mean level.",
                 loc="left", fontsize=9.5, color=SOFT)
    fig.text(0.02, 0.01, "Data: USGS Water Data API; state outline: US Census Bureau. "
             "Coordinates in degrees (WGS 84).", fontsize=8, color=SOFT)
    fig.tight_layout(rect=(0, 0.025, 1, 1.01))
    fig.savefig(ROOT / "figures" / "wells_map.png", dpi=180)


def draw_series(wells, monthly, annual, trends):
    order = [s for s in wells.sort_values("lat", ascending=False)["site_id"]
             if s in set(annual["site_id"])]
    fig, axes = plt.subplots(4, 2, figsize=(9, 10), sharex=True)
    for ax, site in zip(axes.flat, order):
        a = annual[(annual["site_id"] == site) & annual["water_year"].between(2015, 2026)]
        m = monthly[(monthly["site_id"] == site) & monthly["water_year"].between(2015, 2026)]
        base = a["level_m"].mean()
        # Put every month on the axis, so that the line breaks where data are missing.
        every = pd.period_range("2014-10", "2026-09", freq="M")
        line = m.set_index(pd.PeriodIndex(m["month"], freq="M"))["level_m"].reindex(every) - base
        ax.axhline(0, color=GRID, lw=1)
        ax.plot(every.year + (every.month - 0.5) / 12, line, color=BLUE, lw=1, alpha=0.55)
        x = a["water_year"] + 0.25                 # middle of the water year (1 April)
        ax.plot(x, a["level_m"] - base, "o", color=BLUE, ms=6, mec="white", mew=1)
        t = trends.set_index("site_id").loc[site]
        middle = np.median(a["level_m"] - t["slope_cm_per_yr"] / 100 * a["water_year"]) - base
        ends = np.array([a["water_year"].min(), a["water_year"].max()])
        ax.plot(ends + 0.25, middle + t["slope_cm_per_yr"] / 100 * ends, color=ORANGE, lw=2, ls=(0, (5, 2)))
        limit = 7.5 if SHORT[site].startswith("Verna") else 2.5
        ax.set_ylim(-limit, limit)
        ax.set_title(SHORT[site], loc="left", fontsize=10.5, fontweight="bold")
        ax.set_title(f"{signed(t['slope_cm_per_yr'])} cm/yr  ({signed(t['low_95'])} to {signed(t['high_95'])})",
                     loc="right", fontsize=9, color=SOFT)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(2014.6, 2026.9)
        ax.set_xticks(range(2015, 2027, 3))
    for ax in axes[:, 0]:
        ax.set_ylabel("Level (m, relative to mean)")
    fig.suptitle("Water levels in eight wells of the Floridan aquifer system", x=0.015, ha="left",
                 fontsize=13, fontweight="bold")
    fig.text(0.015, 0.948, "North to south. Each level is relative to the well's own 2015\u20132026 mean. "
             "The two Verna panels use a scale three times larger.", fontsize=9.5, color=SOFT)
    handles = [plt.Line2D([], [], color=BLUE, lw=1, alpha=0.55), plt.Line2D([], [], color=BLUE, marker="o", ls="", ms=6),
               plt.Line2D([], [], color=ORANGE, lw=2, ls=(0, (5, 2)))]
    fig.legend(handles, ["Monthly mean", "Water-year mean", "Theil\u2013Sen trend (95% interval in brackets)"],
               loc="lower left", bbox_to_anchor=(0.01, 0.018), ncol=3, frameon=False, fontsize=9)
    fig.text(0.015, 0.008, "Means of daily maximum levels. Data: USGS Water Data API.", fontsize=8, color=SOFT)
    fig.tight_layout(rect=(0, 0.045, 1, 0.975))
    fig.savefig(ROOT / "figures" / "water_levels.png", dpi=180)


if __name__ == "__main__":
    (ROOT / "figures").mkdir(exist_ok=True)
    wells = pd.read_csv(ROOT / "data" / "wells.csv")
    out = ROOT / "results"
    trends = pd.read_csv(out / "trends.csv").query("period == 'common'")
    draw_map(wells, pd.read_csv(out / "screening.csv"), trends)
    draw_series(wells, pd.read_csv(out / "monthly_levels.csv"),
                pd.read_csv(out / "annual_levels.csv"), trends)
