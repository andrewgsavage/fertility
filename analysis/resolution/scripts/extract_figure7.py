"""Read Figure 7 of "Bye bye baby" (p. 16): share of 25-29s cohabiting or married, by education and sex, UK.

The line vertices come from the PDF's vector paths (pdftocairo -svg), scaled by the dashed gridlines at 50, 60
and 70%. 26 points per line, financial years 1998-99 to 2023-24.

Input (not tracked in git): data/resolution/Bye-bye-baby.pdf
Output: analysis/resolution/intermediate/figure7_coupling.csv
"""

import re
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from common.paths import data_dir, intermediate_dir

PDF = data_dir("resolution") / "Bye-bye-baby.pdf"
OUT = intermediate_dir("resolution") / "figure7_coupling.csv"
PATH = re.compile(r'<path fill="none" stroke-width="([\d.]+)"[^>]*? stroke="rgb\(([^)]*)\)"[^>]*? d="([^"]*)" transform="matrix\(([^)]*)\)"')
YEARS = range(1998, 2024)  # financial year starting


def points(d, matrix):
    a, _, _, dd, e, f = (float(v) for v in matrix.split(","))
    return [(a * float(x) + e, dd * float(y) + f) for x, y in re.findall(r"[ML] (-?[\d.]+) (-?[\d.]+)", d)]


def sex(color):
    r, g, b = (float(v.strip("% ")) for v in color.split(","))
    return "Women" if r < 5 else "All" if abs(r - g) < 2 and abs(g - b) < 2 else "Men"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "p.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", "16", "-l", "16", str(PDF), str(svg)], check=True, stderr=subprocess.DEVNULL)
        paths = [(float(w), c, points(d, m)) for w, c, d, m in PATH.findall(svg.read_text(encoding="utf-8"))]
    lines = [p for p in paths if p[0] == 0.834 and len(p[2]) == len(YEARS)]
    grids = [sorted({round(y, 3) for _, y in p[2]}) for p in sorted(paths, key=lambda p: p[2][0][0]) if p[0] == 0.417]
    assert len(lines) == 6 and [len(g) for g in grids] == [3, 3], (len(lines), grids)
    rows = []
    for _, color, pts in lines:
        panel = int(pts[0][0] > 250)  # left panel is non-graduates
        y70, _, y50 = grids[panel]
        rows += [dict(education=["Non-graduate", "Graduate"][panel], sex=sex(color), year=yr,
                      pct=round(50 + 20 * (y50 - y) / (y50 - y70), 2)) for yr, (_, y) in zip(YEARS, pts)]
    d = pd.DataFrame(rows).sort_values(["education", "sex", "year"])
    assert (d.groupby(["education", "sex"]).size() == len(YEARS)).all()
    OUT.parent.mkdir(exist_ok=True)
    d.to_csv(OUT, index=False)
    print(d.pivot(index="year", columns=["sex", "education"], values="pct").round(1).to_string())


if __name__ == "__main__":
    main()
