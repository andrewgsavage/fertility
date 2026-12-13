"""Observed rows of the factor table (docs/factors/index.md).

For 2005-2010 and 2010-2019, prints one table row of arrows: the direction of the median change
across countries, by age, for coupling, couple -> first birth, PPR 0->1, first-birth conditional
ASFRs, PPR 1->2 and second-birth conditional ASFRs. An arrow is down or up when the median moved
by at least 1 point (0.02 in the ratio, 5% in a rate) and at least 60% of countries moved the same
way; otherwise level. Cells the country comparison marks low confidence are left out.

Inputs: analysis/eurostat/outputs/change_matrix.json and change_matrix_2005_2010.html (change_matrix.py);
PPR 1->2 from HFD pft.txt (without the UK).

The counts behind each arrow go to stderr. With --check, exits 1 if a row on the page differs.
"""

import json
import sys
from statistics import median

import pandas as pd

from common.paths import REPO, data_dir, outputs_dir

OUT = outputs_dir("eurostat")
PAGE = REPO / "docs" / "factors" / "index.md"
PFT = data_dir("HFD") / "HFD" / "pft.txt"
WINDOWS = {(2005, 2010): OUT / "change_matrix_2005_2010.html", (2010, 2019): OUT / "change_matrix.json"}

BANDS = ("20_24", "25_29", "30_34", "35_39")
BY_AGES = (25, 30, 35, 40)
# Table columns in page order: matrix row keys and the smallest median that counts as a move.
# PPR 1->2 is not in the matrix.
COLUMNS = {
    "Single → couple": ([f"sum_couple_{b}" for b in BANDS], 1),
    "Couple → first birth": ([f"sum_ratio_{b}" for b in BANDS], 0.02),
    "PPR 0→1": ([f"mothers_by_{a}" for a in BY_AGES], 1),
    "First-birth cond. ASFR": ([f"first_{b}" for b in BANDS], 5),
    "PPR 1→2": (None, 1),
    "Second+ cond. ASFR": ([f"second_{b}" for b in BANDS], 5),
}
SHARE = 0.6
# HFD parts of countries (the whole country is kept) and the UK
HFD_SKIP = ("GBR_NP", "GBRTENW", "GBR_SCO", "GBR_NIR", "DEUTE", "DEUTW", "FRACNP")
LABEL = "Change by age: 20–24, 25–29, 30–34, 35–39 (PPRs: by 25, 30, 35, 40)"


def load_matrix(path, window):
    text = path.read_text(encoding="utf-8")
    start = 0 if path.suffix == ".json" else text.index('{"base"')
    data = json.JSONDecoder().raw_decode(text[start:])[0]
    assert (data["base"], data["end"]) == window, f"{path.name} covers {data['base']}-{data['end']}"
    return {r["key"]: r for r in data["rows"]}


def confident(row):
    low = row.get("low_confidence") or {}
    return [v for c, v in row["cells"].items() if v is not None and not low.get(c)]


def second_child_by_age():
    """{(country, year, age): % of mothers by that age with a second child by it}, from a synthetic
    cohort run through each year's period fertility table."""
    d = pd.read_csv(PFT, sep=r"\s+", skiprows=2, na_values=".", dtype={"x": str})
    d["x"] = d["x"].str.replace("[+-]", "", regex=True).astype(int)
    d = d[~d["Code"].isin(HFD_SKIP)].sort_values("x")
    d[["q1x", "q2x"]] = d[["q1x", "q2x"]].fillna(0)
    out = {}
    for (code, year), g in d.groupby(["Code", "Year"]):
        childless, one, two = 1.0, 0.0, 0.0
        for r in g.itertuples():
            first, second = childless * r.q1x, one * r.q2x
            childless, one, two = childless - first, one + first - second, two + second
            if r.x + 1 in BY_AGES and one + two:
                out[code, year, r.x + 1] = 100 * two / (one + two)
    return out


def ppr12_changes(ppr, window, age):
    def near(code, year):  # the year itself, or one either side
        return next((ppr[code, y, age] for y in (year, year - 1, year + 1) if (code, y, age) in ppr), None)

    pairs = [(near(c, window[0]), near(c, window[1])) for c in sorted({k[0] for k in ppr})]
    return [b - a for a, b in pairs if a is not None and b is not None]


def arrow(changes, threshold):
    m = median(changes)
    if m <= -threshold and sum(v < 0 for v in changes) >= SHARE * len(changes):
        return "↓"
    if m >= threshold and sum(v > 0 for v in changes) >= SHARE * len(changes):
        return "↑"
    return "→"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ppr = second_child_by_age()
    rows = []
    for window, path in WINDOWS.items():
        matrix = load_matrix(path, window)
        cells = []
        for column, (keys, threshold) in COLUMNS.items():
            sets = [confident(matrix[k]) for k in keys] if keys else [ppr12_changes(ppr, window, a) for a in BY_AGES]
            cells.append("".join(arrow(s, threshold) for s in sets))
            detail = " | ".join(f"{median(s):+.2f} (n={len(s)}, {sum(v < 0 for v in s)} fell)" for s in sets)
            print(f"{window[0]}-{window[1]} {column}: {detail}", file=sys.stderr)
        rows.append(f"| {window[0]}–{window[1]} | {LABEL} | " + " | ".join(cells) + " |")
    print("\n".join(rows))
    if "--check" in sys.argv[1:]:
        page = PAGE.read_text(encoding="utf-8").splitlines()
        differing = [r for r in rows if r not in page]
        if differing:
            sys.exit(f"{len(differing)} row(s) differ from {PAGE.name}")
        print("page matches", file=sys.stderr)


if __name__ == "__main__":
    main()
