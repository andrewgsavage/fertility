"""Births by whether the mother had wanted a baby then, by mother's age: Philippines, Colombia, Turkey.

Planning status of births (and current pregnancies) in the three years before each DHS survey, by age at
birth, from the DHS API (PR_PLST_W_THN/LAT/NOM, rescaled to 100), times the survey's 3-year age-specific
fertility rates (FE_FRTR_W_A15/A20/A25). Turkey 2018 isn't in the API: shares (5 years) from table 6.5 and
rates (3 years) from table 5.1 of its report.

Intervals are approximate: binomial on unweighted births with a design effect of 1.5, shares only (rates
taken as known).

Inputs: read from https://api.dhsprogram.com (nothing saved); https://dhsprogram.com/pubs/pdf/FR372/FR372.pdf
Outputs: analysis/DHS/outputs/births_by_intention_dhs.csv, births_by_intention_<country>.html and _share.html
"""

import json
import sys
import urllib.request

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("DHS")
COUNTRIES = {"PH": "Philippines", "CO": "Colombia", "TR": "Turkey"}
AGES = {"<20": "FE_FRTR_W_A15", "20-24": "FE_FRTR_W_A20", "25-29": "FE_FRTR_W_A25"}
NAMES = {"<20": "Under 20", "20-24": "20–24", "25-29": "25–29"}
TURKEY_2018 = {"<20": (79.6, 15.0, 5.4, 200, 30), "20-24": (79.4, 12.0, 8.6, 730, 124), "25-29": (75.3, 12.4, 12.3, 846, 148)}
DEFF = 1.5


def api(ids):
    url = ("https://api.dhsprogram.com/rest/dhs/data?breakdown=all&perpage=20000&f=json&indicatorIds=" + ",".join(ids)
           + "&countryIds=" + ",".join(COUNTRIES))
    with urllib.request.urlopen(url, timeout=120) as r:
        return pd.DataFrame(json.load(r)["Data"])


def load():
    s = api(["PR_PLST_W_THN", "PR_PLST_W_LAT", "PR_PLST_W_NOM"])
    s = s[s.CharacteristicCategory.eq("Age at birth") & s.CharacteristicLabel.isin(AGES)]
    s["years"] = s.ByVariableLabel.str.startswith("Three").map({True: 3, False: 5})
    f = api(list(AGES.values()))
    f = f[f.CharacteristicCategory == "Total"].set_index(["DHS_CountryCode", "SurveyYear", "IndicatorId"]).Value
    rows = []
    for (c, y, w, a), g in s.groupby(["DHS_CountryCode", "SurveyYear", "years", "CharacteristicLabel"]):
        v = g.set_index(g.IndicatorId.str[-3:]).Value
        if (c, y, AGES[a]) in f.index and len(v) == 3:
            rows.append((c, y, w, a, *v[["THN", "LAT", "NOM"]], g.DenominatorUnweighted.iloc[0], f[c, y, AGES[a]]))
    rows += [("TR", 2018, 5, a, *v) for a, v in TURKEY_2018.items()]
    d = pd.DataFrame(rows, columns=["code", "year", "window", "age", "then", "later", "no_more", "births_n", "rate"])
    d["births_n"] = pd.to_numeric(d.births_n)
    d["unintended_pct"] = 100 * (d.later + d.no_more) / (d.then + d.later + d.no_more)
    d["half_width"] = 196 * np.sqrt(DEFF * d.unintended_pct / 100 * (1 - d.unintended_pct / 100) / d.births_n)
    d["unintended"] = d.rate * d.unintended_pct / 100
    d["intended"] = d.rate - d.unintended
    d["ci_rate"] = d.rate * d.half_width / 100
    return d.sort_values(["code", "age", "window", "year"])


def chart(d, code, share):
    x = d[(d.code == code) & ((d.window == 3) | ((d.code == "TR") & (d.year == 2018)))]
    top = 100 if share else 1.08 * x[["intended", "unintended"]].max().max()
    fig = make_subplots(1, 3, subplot_titles=[f"Women {NAMES[a].lower()}" for a in AGES], shared_yaxes=True, horizontal_spacing=0.06)
    for m, n, c in (("intended", "Wanted then", "#1f5fa8"), ("unintended", "Wanted later or not wanted", "#b2182b")):
        for i, a in enumerate(AGES, 1):
            g = x[x.age == a]
            y = g[m] if not share else (g.unintended_pct if m == "unintended" else 100 - g.unintended_pct)
            fig.add_scatter(x=g.year, y=y, mode="lines+markers", name=n, legendgroup=m, showlegend=i == 1, row=1, col=i,
                            line=dict(color=c, width=2.5), marker=dict(size=7),
                            hovertemplate=n + ", %{x} survey: %{y:.0f}" + ("%" if share else " per 1,000") + "<extra></extra>")
    years = sorted(x.year.unique())
    fig.update_yaxes(range=[-0.02 * top, top], ticksuffix="%" if share else "")
    fig.update_yaxes(title="% of births" if share else "Per 1,000 women per year", col=1)
    fig.update_xaxes(tickvals=years, tickangle=-45, showgrid=False)
    fig.update_xaxes(title="Survey year", col=2)
    what = "Share of births" if share else "Births"
    fig.update_layout(title=f"{what} by whether the mother had wanted a baby then, {COUNTRIES[code]}", template="plotly_white",
                      margin=dict(t=80, l=60, r=20, b=140),
                      legend=dict(orientation="h", yref="container", y=0.01, yanchor="bottom", x=0))
    write_html(fig, OUT / f"births_by_intention_{COUNTRIES[code].lower()}{'_share' if share else ''}.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    d.to_csv(OUT / "births_by_intention_dhs.csv", index=False, float_format="%.4g", encoding="utf-8", lineterminator="\n")
    for code in COUNTRIES:
        chart(d, code, False)
        chart(d, code, True)
    print(d[d.year >= 1990].round(1).to_string())
