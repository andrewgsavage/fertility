"""Netherlands, Seks onder je 25e and its predecessor: ever had intercourse by age and sex, from StatLine.

Reads the four StatLine (Landelijke Jeugdmonitor) tables saved as JSON and writes
research/data/survey_so25_ever_intercourse_statline.csv. Nothing is recomputed: the percentages are published.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from common.paths import data_dir  # noqa: E402

SRC = data_dir("SURVEYS") / "so25_statline"
SEX = {"Mannen": "men", "Vrouwen": "women", "Totaal mannen en vrouwen": "both", "Mannen en vrouwen": "both"}
TABLES = {  # table: (survey, year, value column)
    "72034ned": ("StatLine Seksueel gedrag 2009 (72034ned)", 2009, "k__1"),
    "20129NED": ("Seks onder je 25e", 2012, "Relatief_1"),
    "20241NED": ("Seks onder je 25e", 2017, "OoitGeslachtsgemeenschapGehad_1"),
    "20368NED": ("Seks onder je 25e", 2023, "OoitGeslachtsgemeenschapGehad_1"),
}

def read(name):
    return json.loads((SRC / name).read_text(encoding="utf-8"))["value"]

rows = []
for t, (survey, year, col) in TABLES.items():
    char = {x["Key"]: x["Title"] for x in read(f"{t}_pk.json")}
    sex = {x["Key"]: x["Title"] for x in read(f"{t}_g.json")}
    for r in read(f"{t}_data.json"):
        m = re.search(r"(\d+) tot (\d+) jaar", char[r["Persoonskenmerken"]])
        if not m:
            continue
        lo, hi = int(m[1]), int(m[2]) - 1  # "13 tot 16 jaar" = 13 to 15
        rows.append({"survey": survey, "country": "NLD", "year": year, "sex": SEX[sex[r["Geslacht"]].strip()],
                     "age_low": lo, "age_high": hi, "measure": "ever_vaginal_intercourse", "denominator": "all young people",
                     "value": r[col], "unit": "%", "n": "", "weighted": "yes",
                     "source_url": f"https://dataderden.cbs.nl/ODataApi/OData/{t}/TypedDataSet",
                     "locator": f"StatLine {t}, {col}; StatLine age label '{m[0]}'"})
d = pd.DataFrame(rows)
d.to_csv(REPO / "research/data/survey_so25_ever_intercourse_statline.csv", index=False, encoding="utf-8")
print(len(d))
