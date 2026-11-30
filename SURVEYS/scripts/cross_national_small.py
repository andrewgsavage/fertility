"""Small cross-national extracts: CDC RHS (Eastern Europe/Caucasus), UNICEF 15-19 in union (MICS rows),
GGS round 1 union status. RHS and GGS figures are transcribed from the opened PDFs."""
import pathlib
import re

import pandas as pd
from common.paths import data_dir

ROOT = pathlib.Path(__file__).resolve().parents[2]


def row(**k):
    return dict(dict(survey="", country="", year="", sex="", age_low="", age_high="", measure="", denominator="",
                     value="", unit="percent", n="", weighted="", source_url="", locator=""), **k)


def save(name, rs):
    df = pd.DataFrame(rs)
    df.to_csv(ROOT / f"research/data/survey_{name}.csv", index=False, encoding="utf-8")
    print(name, len(df), df.country.nunique(), df.year.min(), df.year.max())


# CDC/ORC Macro 2003, tables 14.1.1 and 14.4.1: no sexual experience, n for 15-19 and 20-24
U = "https://dhsprogram.com/pubs/pdf/OD28/14Chapter14.pdf"
RHS = [("Czech Republic", 1993, "female", 46, 646, 2, 737), ("Moldova", 1997, "female", 79, 747, 17, 910),
       ("Romania", 1999, "female", 74, 924, 22, 1239), ("Russia (three urban areas)", 1999, "female", 51, 748, 8, 1058),
       ("Ukraine", 1999, "female", 68, 1079, 12, 1151), ("Azerbaijan", 2001, "female", 90, 1207, 53, 1207),
       ("Georgia", 1999, "female", 84, 1142, 47, 1246),
       ("Romania", 1993, "female", 84, 745, 30, 896), ("Romania (YARHS)", 1996, "female", 80, 1239, 26, 786),
       ("Romania (YARHS)", 1996, "male", 59, 1322, 7, 725), ("Romania", 1999, "male", 55, 311, 7, 320)]
rs = []
for i, (c, y, s, a, na, b, nb) in enumerate(RHS):
    loc = "Table 14.1.1, p.185" if i < 7 else "Table 14.4.1, p.194"
    for lo, v, n in ((15, a, na), (20, b, nb)):
        rs.append(row(survey="Reproductive Health Survey (CDC)", country=c, year=y, sex=s, age_low=lo, age_high=lo + 4,
                      measure="never_had_sex", denominator="women" if s == "female" else "men", value=v, n=n,
                      source_url=U, locator=loc))
for r in rs:
    r["denominator"] = "all " + r["denominator"]
save("rhs_never_had_sex", rs)

# UNICEF SDMX, MICS rows only
rs = []
for s, sex in (("F", "female"), ("M", "male")):
    ind = f"PT_{s}_15-19_MRD"
    d = pd.read_csv(data_dir("SURVEYS") / "unicef" / f"{ind}.csv")
    d = d[d.DATA_SOURCE.fillna("").str.contains(r"\bMICS", regex=True)]
    for r in d.itertuples():
        rs.append(row(survey=r.DATA_SOURCE.strip(), country=r.REF_AREA, year=r.TIME_PERIOD, sex=sex, age_low=15,
                      age_high=19, measure="currently_married_or_in_union", denominator=f"all {'women' if s == 'F' else 'men'}",
                      value=r.OBS_VALUE, source_url=f"https://sdmx.data.unicef.org/ws/public/sdmxapi/rest/data/UNICEF,GLOBAL_DATAFLOW,1.0/.{ind}..?format=csv",
                      locator=f"{ind} {r.REF_AREA}"))
save("mics_in_union_15_19", rs)

# Liefbroer, Poortman & Seltzer 2015, Table 2: LAT, single, married, cohabiting, N total (unweighted)
U = "https://www.demographic-research.org/volumes/vol32/8/32-8.pdf"
G = {"Romania": (4.2, 24.3, 67.3, 4.3, 11986), "Russia": (8.6, 25.4, 56.5, 9.4, 11226),
     "Georgia": (1.5, 34.4, 54.7, 9.4, 10000), "Bulgaria": (4.8, 28.4, 60.3, 6.6, 12796),
     "Lithuania": (5.2, 38.8, 49.2, 6.8, 10214), "Belgium": (9.5, 22.0, 55.6, 12.9, 7150),
     "Germany": (8.6, 25.9, 56.9, 8.6, 9922), "France": (8.8, 24.1, 52.6, 14.6, 10079),
     "Norway": (9.6, 24.4, 50.4, 15.5, 14824), "Hungary": (4.4, 31.4, 55.0, 9.3, 13538)}
rs = []
for c, (lat, si, ma, co, n) in G.items():
    assert abs(lat + si + ma + co - 100) < 0.25, c
    for m, v in (("living_apart_together", lat), ("single", si), ("married", ma), ("cohabiting", co)):
        rs.append(row(survey="GGS round 1 (wave 1)", country=c, sex="both", age_low=18, age_high=79, measure=m,
                      denominator="all adults", value=v, n=n, weighted="yes", source_url=U, locator="Table 2, pp.266-267"))
save("ggs_union_status", rs)
