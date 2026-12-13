"""US: share of young women and men who do not intend to have any (more) children, NSFG 2002 to 2024-25.

INTENT recode (intentions for additional births, using the joint intention of cohabiting and married couples):
1 intend, 2 do not intend, 3 don't know; 2022-23 and later also have a small code 4, left out of the
denominator. Shares are weighted with each period's final weight. "Childless" is PARITY = 0 for women and
BIOKIDS = 0 (from 2022-23, EVBIOKID = 5 or not asked) for men. The 2024-25 male file is not held. People who cannot have children answer "do not intend".

Inputs, in data_dir("SURVEYS")/nsfg (see nsfg_measures.py for URLs), plus
  NSFG_2024_2025_FemRespPUFData.sas7bdat / NSFG_2024_2025_MaleRespPUFData.sas7bdat when present.
Outputs: research/data/survey_nsfg_intend_none.csv, analysis/SURVEYS/outputs/nsfg_intend_none_childless.html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from nsfg_measures import DIR, FTP, OUT, WAVES, read
from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

WAVES = dict(WAVES)
if (DIR / "NSFG_2024_2025_FemRespPUFData.sas7bdat").exists():
    WAVES["2024-2025"] = ("NSFG_2024_2025_FemRespPUFData.sas7bdat", None,
                          "NSFG_2024_2025_MaleRespPUFData.sas7bdat", None, "wgt2024_2025")
BANDS = [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39)]
MID = {"2002": 2002.5, "2006-2010": 2008.5}  # fieldwork midpoints; two-year rounds at their middle


def mid(period):
    if period in MID:
        return MID[period]
    a, b = map(int, period.split("-"))
    return (a + b + 1) / 2


def load():
    out = []
    for period, (fd, fs, md, ms, w) in WAVES.items():
        for sex, dat, dct, kids in [("female", fd, fs, "parity"), ("male", md, ms, "biokids")]:
            if not (DIR / dat).exists():
                continue
            if sex == "male" and dct is None:  # 2022+ male file: EVBIOKID (1 yes, 5 no, blank if not asked) instead of BIOKIDS
                d = read(dat, dct, ["ager", "intent", "evbiokid", w]).rename(columns={w: "w"})
                e = d.pop("evbiokid")
                d["kids"] = e.map({1: 1, 5: 0}).where(e.notna(), 0)  # 8, 9 refused/don't know drop out
            else:
                d = read(dat, dct, ["ager", "intent", kids, w]).rename(columns={w: "w", kids: "kids"})
            d["year"], d["sex"] = period, sex
            d["url"] = FTP + ("Datasets/NSFG/" if dct else "NSFG/") + dat
            out.append(d)
    d = pd.concat(out, ignore_index=True)
    d["none"] = d.intent.map({1: 0.0, 2: 1.0, 3: 0.0})  # code 4 (2022+) and missing drop out
    return d


def table(d):
    rows = []
    for (year, sex), g in d.groupby(["year", "sex"], sort=False):
        for lo, hi in BANDS:
            b = g[g.ager.between(lo, hi) & g.none.notna()]
            for denom, s in [("all respondents", b), ("childless", b[b.kids == 0])]:
                if len(s) < 50:
                    continue
                rows.append(dict(survey="NSFG", country="USA", year=year, sex=sex, age_low=lo, age_high=hi,
                                 measure="does not intend to have any (more) children", denominator=denom,
                                 value=round(100 * np.average(s.none, weights=s.w), 1), unit="percent",
                                 n=len(s), weighted="yes", source_url=s.url.iloc[0],
                                 locator="INTENT=2 among INTENT 1-3"))
    return pd.DataFrame(rows)


def plot(t, denom, title):
    fig = go.Figure()
    for sex, dash in [("female", "solid"), ("male", "dot")]:
        for lo, hi in BANDS[:4]:  # 35-39 has small childless samples; kept in the CSV
            s = t[(t.sex == sex) & (t.denominator == denom) & (t.age_low == lo)]
            if s.empty:
                continue
            label = f"{'Women' if sex == 'female' else 'Men'} {lo}–{hi}"
            fig.add_trace(go.Scatter(
                x=s.year.map(mid), y=s.value, name=label, mode="lines+markers",
                line=dict(color=age_color((lo, hi)), dash=dash, width=2.5 if sex == "female" else 1.8),
                customdata=s[["year", "n"]], legendgroup=sex, visible=True if sex == "female" else "legendonly",
                hovertemplate=label + ", %{customdata[0]}: %{y:.1f}% (n=%{customdata[1]})<extra></extra>"))
    fig.add_vline(x=2021, line=dict(color="#bbbbbb", dash="dash", width=1))
    fig.update_yaxes(title_text="% not intending any (more) children", rangemode="tozero")
    fig.update_xaxes(title_text="Survey year (midpoint)")
    fig.update_layout(template="plotly_white", title=title, hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.18), margin=dict(t=70, b=130))
    return fig


def main():
    t = table(load())
    t.to_csv(OUT / "survey_nsfg_intend_none.csv", index=False, encoding="utf-8", lineterminator="\n")
    o = outputs_dir("SURVEYS")
    o.mkdir(parents=True, exist_ok=True)
    write_html(plot(t, "childless", "US: childless adults not intending to have children, by age"),
               o / "nsfg_intend_none_childless.html")
    p = t[t.age_low.between(20, 34)].pivot_table(index=["sex", "denominator", "age_low"], columns="year",
                                                  values="value", sort=False)
    print(p.to_string())


if __name__ == "__main__":
    main()
