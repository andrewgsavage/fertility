"""Mexico: women with no children whose ideal number of children is zero, by age, ENADID 2009 to 2023.

INEGI open microdata, woman module: ideal number asked of women with no children (2009 item 6.12, later rounds 7.10).
Answers that aren't a number are left out. Weighted.

Inputs: data_dir("SURVEYS")/desire-cross-national/mexico (e14.zip, e18.zip, e23.zip, x09/tr_cmu.dbf), from
https://www.inegi.org.mx/programas/enadid/<year>/ .
Outputs: research/data/survey_enadid_ideal_none.csv, analysis/SURVEYS/outputs/enadid_ideal_none.html
"""

import re
import zipfile

import pandas as pd
import plotly.graph_objects as go

from common.dbf import read_dbf, to_int
from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

SRC = data_dir("SURVEYS") / "desire-cross-national" / "mexico"
BANDS = [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 49)]


def load(year):
    """age, ideal (missing if not asked), weight"""
    if year == 2009:
        r = read_dbf(SRC / "x09" / "tr_cmu.dbf", ["P5_2_1", "P6_12", "FAC_MUJER"])
        d = pd.DataFrame({k: to_int(v) for k, v in r.items()})
        return d.set_axis(["age", "ideal", "w"], axis=1)
    z = zipfile.ZipFile(SRC / f"e{year % 100}.zip")
    name = next(n for n in z.namelist() if re.search(r"mujer1.*conjunto_de_datos/(conjunto|tmmujer).*csv$", n))
    want = ["p5_2", "p5_2_1", "p7_10", "fac_per", "fac_mod"]
    d = pd.read_csv(z.open(name), encoding="latin1", dtype=str, usecols=lambda c: c.lower().strip('"') in want)
    d = d.rename(columns=str.lower).apply(pd.to_numeric, errors="coerce")
    age = "p5_2" if "p5_2" in d else "p5_2_1"
    w = "fac_mod" if "fac_mod" in d else "fac_per"
    return d[[age, "p7_10", w]].set_axis(["age", "ideal", "w"], axis=1)


def table():
    rows = []
    for year in (2009, 2014, 2018, 2023):
        d = load(year)
        for lo, hi in BANDS:
            g = d[d.age.between(lo, hi) & d.ideal.between(0, 30)]
            rows.append(dict(survey="ENADID", country="MEX", year=year, sex="female", age_low=lo, age_high=hi,
                             measure="ideal number of children is zero", denominator="women with no children",
                             value=round(100 * g.w[g.ideal == 0].sum() / g.w.sum(), 1), unit="percent", n=len(g),
                             weighted="yes", source_url=f"https://www.inegi.org.mx/programas/enadid/{year}/",
                             locator="item 6.12" if year == 2009 else "item 7.10"))
    return pd.DataFrame(rows)


def main():
    t = table()
    t.to_csv(REPO / "research" / "data" / "survey_enadid_ideal_none.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    fig = go.Figure()
    for lo, hi in BANDS[:5]:
        s = t[t.age_low == lo]
        fig.add_trace(go.Scatter(x=s.year, y=s.value, name=f"{lo}–{hi}", mode="lines+markers",
                                 line=dict(color=age_color((lo, hi)), width=2.5), customdata=s.n,
                                 hovertemplate=f"{lo}–{hi}, " + "%{x}: %{y}% (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(title_text="% whose ideal is no children", rangemode="tozero")
    fig.update_xaxes(title_text="Survey year", tickvals=[2009, 2014, 2018, 2023])
    fig.update_layout(template="plotly_white", title="Mexico: women with no children whose ideal is none, by age",
                      hovermode="closest", legend=dict(title="Age", orientation="h", x=0, y=-0.18),
                      margin=dict(t=70, b=110))
    write_html(fig, outputs_dir("SURVEYS") / "enadid_ideal_none.html")
    print(t.pivot(index="age_low", columns="year", values="value").to_string(), "\nsmallest n", t.n.min())


if __name__ == "__main__":
    main()
