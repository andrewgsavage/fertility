"""Mexico: women with no children whose ideal number of children is zero, by age, ENADID 1997 to 2023, and those who
wouldn't like to have children, 1997 to 2018.

INEGI open microdata, woman module: ideal number asked of women with no children (2009 item 6.12, later rounds 7.10).
Answers that aren't a number are left out. Weighted. The wording changed slightly in 2014.
"Would you like to have children?" is asked of women with no live birth who aren't pregnant (1997 item 11.4, 2006 7.4,
2009 6.9, later 7.7); "don't know" and, from 2014, "yes, but can't" stay in the base. In 2023 it became "do you intend, or will
you try, to have children?", so that round is left out.

Inputs: data_dir("SURVEYS")/desire-cross-national/mexico (e14.zip, e18.zip, e23.zip, x09/tr_cmu.dbf), from
https://www.inegi.org.mx/programas/enadid/<year>/ , and enadid-1997-2006, from
https://uisp.insp.mx/resources/docs/encuestoteca/enadid/<year>/bd/ .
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
OLD = data_dir("SURVEYS") / "enadid-1997-2006"
BANDS = [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 49)]


def load(year):
    """Women with no live birth: age, ideal, wants (1 yes, 2 no, other answers 9, missing if not asked), weight."""
    names = ["age", "ideal", "wants", "w"]
    if year == 1997:
        d = pd.read_csv(OLD / "ENADID97_CMU.csv", encoding="latin1", low_memory=False)
        d = d[d.P9_7.isna()]
        return d.assign(wants=d.P11_4.map({5: 1, 6: 2, 8: 9, 9: 9}))[["P9_2A", "P11_6A", "wants", "FAC_MUJ"]].set_axis(names, axis=1)
    if year == 2006:
        d = pd.read_csv(OLD / "ENADID06_Mujer.csv", encoding="latin1", low_memory=False)
        d = d[d.h_nac_vi == 0]
        return d.assign(ideal=pd.to_numeric(d.p07d06, errors="coerce"), wants=d.p07d04.where(d.p07d02 != 1))[
            ["p05d0201", "ideal", "wants", "fac_muje"]].set_axis(names, axis=1)
    if year == 2009:
        r = read_dbf(SRC / "x09" / "tr_cmu.dbf", ["P5_2_1", "P6_12", "P6_9", "FAC_MUJER"])
        d = pd.DataFrame({k: to_int(v) for k, v in r.items()})
        d = d[["P5_2_1", "P6_12", "P6_9", "FAC_MUJER"]].set_axis(names, axis=1)  # read_dbf keeps the file's order
        return d.assign(wants=d.wants.where(d.wants > 0))
    z = zipfile.ZipFile(SRC / f"e{year % 100}.zip")
    name = next(n for n in z.namelist() if re.search(r"mujer1.*conjunto_de_datos/(conjunto|tmmujer).*csv$", n))
    want = ["p5_2", "p5_2_1", "p7_10", "p7_7", "fac_per", "fac_mod"]
    d = pd.read_csv(z.open(name), encoding="latin1", dtype=str, usecols=lambda c: c.lower().strip('"') in want)
    d = d.rename(columns=str.lower).apply(pd.to_numeric, errors="coerce")
    age = "p5_2" if "p5_2" in d else "p5_2_1"
    w = "fac_mod" if "fac_mod" in d else "fac_per"
    d = d[d.p7_10.notna()]
    wants = d.p7_7.map({1: 1, 2: 9, 3: 2, 9: 9})
    return d.assign(wants=wants)[[age, "p7_10", "wants", w]].set_axis(names, axis=1)


def table():
    rows = []
    for year in (1997, 2006, 2009, 2014, 2018, 2023):
        d = load(year)
        url = (f"https://uisp.insp.mx/resources/docs/encuestoteca/enadid/{year}/bd/" if year < 2009 else
               f"https://www.inegi.org.mx/programas/enadid/{year}/")
        for lo, hi in BANDS:
            g = d[d.age.between(lo, hi) & d.ideal.between(0, 30)]
            rows.append(dict(survey="ENADID", country="MEX", year=year, sex="female", age_low=lo, age_high=hi,
                             measure="ideal number of children is zero", denominator="women with no children",
                             value=round(100 * g.w[g.ideal == 0].sum() / g.w.sum(), 1), unit="percent", n=len(g),
                             weighted="yes", source_url=url,
                             locator={1997: "item 11.6", 2006: "item 7.6", 2009: "item 6.12"}.get(year, "item 7.10")))
            if year < 2023:
                g = d[d.age.between(lo, hi) & d.wants.notna()]
                rows.append(rows[-1] | dict(
                    measure="wants no children", denominator="women with no live birth, not pregnant",
                    value=round(100 * g.w[g.wants == 2].sum() / g.w.sum(), 1), n=len(g),
                    locator={1997: "item 11.4", 2006: "item 7.4", 2009: "item 6.9"}.get(year, "item 7.7")))
    return pd.DataFrame(rows)


def main():
    t = table()
    t.to_csv(REPO / "research" / "data" / "survey_enadid_ideal_none.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    t = t[(t.measure == "ideal number of children is zero") & (t.year >= 2000)]
    fig = go.Figure()
    for lo, hi in BANDS[:5]:
        s = t[t.age_low == lo]
        fig.add_trace(go.Scatter(x=s.year, y=s.value, name=f"{lo}–{hi}", mode="lines+markers",
                                 line=dict(color=age_color((lo, hi)), width=2.5), customdata=s.n,
                                 hovertemplate=f"{lo}–{hi}, " + "%{x}: %{y}% (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(title_text="% whose ideal is no children", rangemode="tozero")
    fig.update_xaxes(title_text="Survey year", tickvals=[2006, 2009, 2014, 2018, 2023])
    fig.update_layout(template="plotly_white", title="Mexico: women with no children whose ideal is none, by age",
                      hovermode="closest", legend=dict(title="Age", orientation="h", x=0, y=-0.18),
                      margin=dict(t=70, b=110))
    write_html(fig, outputs_dir("SURVEYS") / "enadid_ideal_none.html")
    print(t.pivot(index="age_low", columns="year", values="value").to_string(), "\nsmallest n", t.n.min())


if __name__ == "__main__":
    main()
