"""Peru: ideal number of children by age, ENDES 2009-2025 (INEI open microdata).

All women aged 15-49, weighted. V613 is the ideal number (question 616A); codes of 90 and over are answers that aren't
a number. V602 asks whether she would like a (another) child or would rather have none (question 602); 3 is none.
V005 (weight) and V012 (age) come from REC0111. Childless
women have V219 (living children plus a current pregnancy) of 0, from RE223132.

`--extract` reads the SPSS files and writes peru_ideal_extract.csv.gz beside them. It needs pyreadstat, which isn't in
the pixi environment; the other steps don't.

Inputs: data_dir("SURVEYS")/census-wanting-children/more/pe_micro/<code>-Modulo<module>.zip, from
https://proyectos.inei.gob.pe/iinei/srienaho/descarga/SPSS/ (Windows curl.exe; Git Bash curl fails the certificate).
Outputs: research/data/survey_peru_ideal_children.csv, analysis/SURVEYS/outputs/per_ideal_none.html, per_ideal_mean.html,
per_ideal_none_childless.html
"""

import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

from common.paths import REPO, data_dir, outputs_dir

SRC = data_dir("SURVEYS") / "census-wanting-children" / "more" / "pe_micro"
EXTRACT = SRC / "peru_ideal_extract.csv.gz"
OLD, NEW = (66, 71, 67), (1631, 1635, 1632)  # modules holding REC0111, RE516171 and RE223132
FILES = {2009: (238, OLD), 2010: (260, OLD), 2011: (290, OLD), 2012: (323, OLD), 2013: (407, OLD), 2014: (441, OLD),
         2015: (504, OLD), 2016: (548, OLD), 2017: (605, OLD), 2018: (638, OLD), 2019: (691, OLD), 2020: (739, NEW),
         2021: (760, NEW), 2022: (786, NEW), 2023: (910, NEW), 2024: (968, NEW),
         2025: (1038, NEW)}
PUBLISHED = {2009: 2.6, 2010: 2.3, 2011: 2.7, 2012: 2.5, 2013: 2.5, 2014: 2.6}  # % none, ENDES 2014 report, chapter 6
SKIP = [2020, 2021]  # 2020 partly by telephone; 8% without an answer in 2021
URL = "https://proyectos.inei.gob.pe/iinei/srienaho/descarga/SPSS/{}-Modulo{}.zip"


def read_sav(code, module, name, cols):
    import pyreadstat

    z = zipfile.ZipFile(SRC / f"{code}-Modulo{module}.zip")
    (member,) = [n for n in z.namelist() if n.lower().endswith(".sav")
                 and any(k in n.split("/")[-1].upper() for k in name.split("|"))]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "x.sav"
        f.write_bytes(z.read(member))
        _, meta = pyreadstat.read_sav(f, metadataonly=True, encoding="latin1")
        d, _ = pyreadstat.read_sav(f, usecols=[c for c in meta.column_names if c.upper() in cols], encoding="latin1")
    d.columns = [c.upper() for c in d]
    d["CASEID"] = d.CASEID.astype(str).str.split().str.join("-")
    return d


def extract_year(item):
    year, (code, (m1, m2, m3)) = item
    d = read_sav(code, m1, "REC0111", {"CASEID", "V005", "V012"}).merge(
        read_sav(code, m2, "516171", {"CASEID", "V613", "V602"}), on="CASEID", validate="1:1").merge(
        read_sav(code, m3, "223132|212232", {"CASEID", "V219"}), on="CASEID", how="left", validate="1:1")
    assert d.V219.notna().mean() > 0.999, (year, d.V219.isna().sum())
    return d[d.V012.between(15, 49)].assign(year=year)[["year", "V005", "V012", "V613", "V219", "V602"]]


def extract():
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(3) as ex:
        pd.concat(ex.map(extract_year, FILES.items())).to_csv(EXTRACT, index=False)


def main():
    import math

    import plotly.graph_objects as go
    from census_wanting_children import row

    from common.plot_colors import age_color
    from common.plotting import write_html
    from common.smooth import trend_traces

    d = pd.read_csv(EXTRACT)
    d["none"], d["given"] = d.V613 == 0, d.V613 < 90
    d["wants_none"] = d.V602 == 3
    for y, p in PUBLISHED.items():
        g = d[d.year == y]
        got = 100 * g.V005[g.none].sum() / g.V005.sum()
        assert abs(got - p) < 0.06, (y, got, p)
    rows = []
    d["who"] = "all"
    both = pd.concat([d, d[d.V219 == 0].assign(who="no living children, not pregnant")])
    for (who, y, lo), g in both.groupby(["who", "year", both.V012 // 5 * 5]):
        w, k = g.V005, g[g.given]
        p, neff = w[g.none].sum() / w.sum(), w.sum() ** 2 / (w**2).sum()
        se = 100 * math.sqrt(1.5 * p * (1 - p) / neff)
        for m, x, u in (("ideal is no children", round(100 * p, 1), "percent"),
                        ("ideal number of children", round((k.V613 * k.V005).sum() / k.V005.sum(), 2), "children"),
                        ("no numeric answer", round(100 * w[~g.given].sum() / w.sum(), 1), "percent")):
            r = row("INEI ENDES", "PER", y, "female", (int(lo), int(lo) + 4), m, who, x, u,
                    URL.format(FILES[y][0], FILES[y][1][1]), "microdata, V613")
            rows.append(r | {"n": len(g), "se": round(se, 2) if m == "ideal is no children" else ""})
        if who != "all" and y not in SKIP:  # over half have no answer to V602 in 2020 and 7% in 2021
            p = w[g.wants_none].sum() / w.sum()
            r = row("INEI ENDES", "PER", y, "female", (int(lo), int(lo) + 4), "wants no children", who, round(100 * p, 1),
                    "percent", URL.format(FILES[y][0], FILES[y][1][1]), "microdata, V602")
            rows.append(r | {"n": len(g), "se": round(100 * math.sqrt(1.5 * p * (1 - p) / neff), 2)})
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_peru_ideal_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")

    childless = "no living children, not pregnant"
    for who, top, m, title, ytitle, name, zero in (
        ("all", 40, "ideal is no children", "Peru: women whose ideal is no children, by age", "% of all women",
         "per_ideal_none", True),
        (childless, 30, "ideal is no children", "Peru: women without children whose ideal is none, by age",
         "% of women without children", "per_ideal_none_childless", True),
        ("all", 40, "ideal number of children", "Peru: average ideal number of children, by age", "Children",
         "per_ideal_mean", False)):
        fig = go.Figure()
        for lo in range(15, top, 5):
            s, label = t[(t.denominator == who) & (t.measure == m) & (t.age_low == lo) & ~t.year.isin([2020] if who == childless else SKIP)], f"{lo}–{lo + 4}"
            if who == childless:
                fig.add_traces(trend_traces(s.year, s.value, name=label, color=age_color((lo, lo + 4)),
                                            hovertemplate=label + ", %{x}: %{y}%<extra></extra>"))
                continue
            for part, light in ((s[s.year <= 2010], True), (s[s.year >= 2010], False)):
                fig.add_trace(go.Scatter(x=part.year, y=part.value, name=label, legendgroup=label, showlegend=not light,
                                         mode="lines" if light else "lines+markers", opacity=0.4 if light else 1,
                                         line=dict(color=age_color((lo, lo + 4)), width=1.5 if light else 2.5),
                                         hovertemplate=label + ", %{x}: %{y}<extra></extra>"))
        fig.update_yaxes(title_text=ytitle, rangemode="tozero" if zero else "normal")
        fig.update_xaxes(title_text="Survey year", dtick=2, tick0=2010)
        fig.update_layout(template="plotly_white", title=title, hovermode="closest", margin=dict(t=70, b=110),
                          legend=dict(title="Age", orientation="h", x=0, y=-0.18))
        write_html(fig, outputs_dir("SURVEYS") / f"{name}.html")
    print(t.pivot_table(index=["denominator", "measure", "age_low"], columns="year", values="value").to_string())
    print(t[t.se != ""].astype({"se": float}).groupby(["denominator", "year"]).se.max().to_string())


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else main()
