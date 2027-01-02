"""The metropolitan area each survey area (PUMA) is in, and published rents by metropolitan area.

A PUMA belongs to the metropolitan area (2023 boundaries) that contains its internal point. The same boundaries are
used for the 2010 PUMAs (survey years 2012-2021) and the 2020 PUMAs (from 2022), so a metropolitan area means the same place
throughout, apart from PUMAs that straddle its edge.

Sources: Census Bureau TIGERweb map service (PUMA points, metropolitan boundaries) and data.census.gov table B25064
(median gross rent, ACS 1-year).
Outputs: data/NSO/living_arrangements/usa/puma_metro.csv, metro_rent.csv
"""

import json
import subprocess
import urllib.parse

import by_education as be
import numpy as np
import pandas as pd

OUT = be.ROOT / "usa"
WEB = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
PUMAS = {2010: "tigerWMS_Census2010/MapServer/0", 2020: "tigerWMS_ACS2024/MapServer/0"}
METROS = "tigerWMS_ACS2024/MapServer/93"
RENT = "https://data.census.gov/api/access/data/table?id=ACSDT1Y{y}.B25064&g=010XX00US$31000M1"


def get(url, **q):
    url += "?" + urllib.parse.urlencode(q) if q else ""
    return json.loads(subprocess.run(["curl", "-sSfg", "--retry", "3", "-m", "90", url], check=True, capture_output=True).stdout)


def query(layer, fields, geometry=False, page=1000):
    out = []
    while True:
        r = get(WEB + layer + "/query", where="1=1", outFields=fields, f="json", returnGeometry=str(geometry).lower(), outSR=4326,
                maxAllowableOffset=0.002, resultOffset=len(out), resultRecordCount=page)
        out += r["features"]
        if not r["features"] or len(r["features"]) < page and not r.get("exceededTransferLimit"):
            return out


def inside(x, y, rings):
    """Even-odd test of points against all rings of a polygon, so holes are excluded."""
    hit = np.zeros(len(x), bool)
    for ring in rings:
        p = np.array(ring)
        for (x1, y1), (x2, y2) in zip(p[:-1], p[1:]):
            if y1 != y2:
                hit ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return hit


def main():
    metros = query(METROS, "GEOID,BASENAME", geometry=True, page=50)
    print("metropolitan areas", len(metros))
    parts = []
    for v, layer in PUMAS.items():
        d = pd.DataFrame([f["attributes"] for f in query(layer, "GEOID,AREALAND,INTPTLAT,INTPTLON")])
        d["vintage"], d["state"], d["puma"] = v, d.GEOID.str[:2].astype(int), d.GEOID.str[2:].astype(int)
        x, y = d.INTPTLON.astype(float).to_numpy(), d.INTPTLAT.astype(float).to_numpy()
        d["metro"], d["metro_name"] = "", ""
        for m in metros:
            hit = inside(x, y, m["geometry"]["rings"])
            d.loc[hit, ["metro", "metro_name"]] = m["attributes"]["GEOID"], m["attributes"]["BASENAME"]
        print(v, len(d), "PUMAs,", (d.metro != "").sum(), "in a metropolitan area")
        parts.append(d[["vintage", "state", "puma", "AREALAND", "metro", "metro_name"]])
    pd.concat(parts).to_csv(OUT / "puma_metro.csv", index=False)
    rent = []
    for y in (2012, 2013, 2014, 2022, 2023, 2024):
        t = get(RENT.format(y=y))["response"]["data"]
        d = pd.DataFrame(t[1:], columns=t[0])
        rent.append(pd.DataFrame({"year": y, "metro": d.GEO_ID.str[-5:], "name": d.NAME, "rent": pd.to_numeric(d.B25064_001E, errors="coerce")}))
        print(y, len(d))
    pd.concat(rent).to_csv(OUT / "metro_rent.csv", index=False)


if __name__ == "__main__":
    main()
