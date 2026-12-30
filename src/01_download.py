"""Step 1. Download the well list and the daily series from the USGS Water Data API.

Writes data/wells.csv, data/daily_levels.csv, data/florida.geojson and
data/download_info.json. All requests are read-only and need no key.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

DATA = Path(__file__).resolve().parents[1] / "data"
API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections"
CENSUS = ("https://tigerweb.geo.census.gov/arcgis/rest/services/"
          "Generalized_ACS2023/State_County/MapServer")

AQUIFER = "S400FLORDN"          # Floridan aquifer system (national aquifer code)
PARAMETERS = {"62610": "NGVD29", "62611": "NAVD88"}   # level above datum, feet
START_BY = "2016-12-31"         # the record must begin by this date ...
ACTIVE_ON = "2026-11-01"        # ... and still be running on this one
LAST_DAY = "2026-09-30"         # end of water year 2026: fixed, so reruns match

session = requests.Session()


def get_items(collection, **params):
    """Return every feature of an API query, following the 'next' links."""
    url = f"{API}/{collection}/items"
    params = {"f": "json", "limit": 10000, **params}
    features = []
    while url:
        answer = session.get(url, params=params, timeout=180)
        answer.raise_for_status()
        page = answer.json()
        features += page.get("features", [])
        url = next((k["href"] for k in page.get("links", []) if k["rel"] == "next"), None)
        params = None           # the 'next' link already carries them
    return features


def find_wells():
    series = pd.DataFrame(
        f["properties"] for code in PARAMETERS
        for f in get_items("time-series-metadata", parameter_code=code,
                           state_name="Florida", computation_period_identifier="Daily"))
    series["begin"] = series["begin"].str[:10]
    series["end"] = series["end"].str[:10]
    series = series[(series["begin"] <= START_BY) & (series["end"] >= ACTIVE_ON)]

    sites = []
    for f in get_items("monitoring-locations", state_name="Florida",
                       national_aquifer_code=AQUIFER):
        if f.get("geometry"):
            lon, lat = f["geometry"]["coordinates"][:2]
            sites.append({**f["properties"], "lon": lon, "lat": lat})
    wells = series.merge(pd.DataFrame(sites), left_on="monitoring_location_id",
                         right_on="id", suffixes=("", "_site"))
    wells["datum"] = wells["parameter_code"].map(PARAMETERS)
    # Some wells publish the same record in both datums. Keep one per well: NAVD88.
    wells = (wells.sort_values(["monitoring_location_id", "datum"])
                  .drop_duplicates("monitoring_location_id"))
    columns = {"monitoring_location_id": "site_id", "monitoring_location_name": "name",
               "county_name": "county", "lat": "lat", "lon": "lon", "id": "series_id",
               "parameter_code": "parameter_code", "datum": "datum",
               "computation_identifier": "daily_statistic", "begin": "begin",
               "aquifer_code": "aquifer_code", "aquifer_type_code": "aquifer_type_code",
               "well_constructed_depth": "depth_ft"}
    return wells[list(columns)].rename(columns=columns).reset_index(drop=True)


def download_daily(wells):
    parts = []
    for series_id, site_id in zip(wells["series_id"], wells["site_id"]):
        rows = [f["properties"] for f in
                get_items("daily", time_series_id=series_id, skipGeometry="true")]
        part = pd.DataFrame(rows)[["time", "value", "unit_of_measure",
                                   "approval_status", "qualifier"]]
        part.insert(0, "site_id", site_id)
        parts.append(part)
        print(f"{site_id}  {len(part):6d} daily values")
    daily = pd.concat(parts, ignore_index=True)
    daily["time"] = daily["time"].str[:10]
    daily = daily[daily["time"] <= LAST_DAY]
    return daily.sort_values(["site_id", "time"]).reset_index(drop=True)


def download_florida():
    """State outline for the map (US Census Bureau, generalized boundary)."""
    layers = session.get(CENSUS, params={"f": "json"}, timeout=60).json()["layers"]
    # The first layer with this name only draws labels, so take the last one.
    layer = [k["id"] for k in layers if k["name"] == "States 5M"][-1]
    answer = session.get(f"{CENSUS}/{layer}/query", timeout=120, params={
        "where": "STATE='12'", "outFields": "NAME", "outSR": 4326, "f": "geojson"})
    answer.raise_for_status()
    outline = answer.json()
    if not outline.get("features"):         # the service reports errors with status 200
        raise RuntimeError(f"No state outline returned: {outline}")
    return outline


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    wells = find_wells()
    wells.to_csv(DATA / "wells.csv", index=False)
    daily = download_daily(wells)
    daily.to_csv(DATA / "daily_levels.csv", index=False)
    (DATA / "florida.geojson").write_text(json.dumps(download_florida()), encoding="utf-8")
    info = {"downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": API, "last_day_kept": LAST_DAY,
            "wells": len(wells), "daily_values": len(daily)}
    (DATA / "download_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(info)
