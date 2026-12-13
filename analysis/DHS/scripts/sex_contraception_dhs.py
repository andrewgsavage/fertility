"""Sex, unions and contraception by age in the Philippines, Colombia and Turkey, set against births by intention.

DHS API, all women by 5-year age group: never had sex and time since last sex (SX_LSEX_W_*), in a union
(MA_MSTA_W_UNI), current method (FP_CUSA_W_*). Turkey asks sex and contraception of ever-married women only, so
its use among all women = use among married women (FP_CUSM_W_*) x share married (matches FP_CUSA_W_* where both
exist). Turkey 2018: tables 4.1 and 7.4 of report FR372. Colombia 2025: tables 5.9 and 5.12 of the ENDS 2025
chapter on unions; its contraception tables are for women who have ever used a method, so they aren't used.

Inputs: read from https://api.dhsprogram.com (nothing saved); births from analysis/DHS/outputs/births_by_intention_dhs.csv
Outputs: analysis/DHS/outputs/sex_contraception_dhs.csv, <country>_sex.html, <country>_contraception.html,
  <country>_exposure.html, turkey_marriage_contraception.html (no turkey_sex.html)
"""

import json
import sys
import urllib.request

import pandas as pd
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("DHS")
COUNTRIES = {"PH": "Philippines", "CO": "Colombia", "TR": "Turkey"}
AGES = {"15-19": "15–19", "20-24": "20–24", "25-29": "25–29"}
METHODS = {"Implant or IUD": ["IMP", "IUD"], "Injectable": ["INJ"], "Pill": ["PIL"], "Condom": ["MCN"],
           "Sterilisation (her)": ["FST"], "Withdrawal, rhythm, other traditional": ["TRA"]}
COLORS = {"Implant or IUD": "#1b7837", "Injectable": "#8c6bb1", "Pill": "#1f78b4", "Condom": "#e6a700",
          "Sterilisation (her)": "#7f7f7f", "Withdrawal, rhythm, other traditional": "#d9772b"}
# Colombia 2025: never had sex, sex in past 4 weeks, in the past year before that, in a union (married + cohabiting)
CO_2025 = {"15-19": (60.6, 20.3, 12.7, 11.1), "20-24": (16.3, 48.8, 23.2, 34.5), "25-29": (5.8, 57.8, 22.7, 47.9)}
# Turkey 2018, married women: any method, then METHODS; share married
TR_2018 = {"15-19": (36.2, 1.2, 2.5, 0.0, 15.3, 0.0, 17.2, 4.8), "20-24": (52.6, 10.1, 2.4, 4.8, 16.2, 0.1, 18.9, 39.7),
           "25-29": (69.1, 11.7, 1.5, 5.2, 24.5, 1.5, 24.7, 71.2)}


def api(ids, country):
    out, page = [], 1
    while True:
        url = ("https://api.dhsprogram.com/rest/dhs/data?breakdown=all&perpage=5000&f=json&indicatorIds="
               + ",".join(ids) + f"&countryIds={country}&page={page}")
        with urllib.request.urlopen(url, timeout=120) as r:
            d = json.load(r)
        out += d["Data"]
        if page >= d["TotalPages"]:
            return pd.DataFrame(out)
        page += 1


def load():
    codes = [m for v in METHODS.values() for m in v]
    rows = []
    for c in COUNTRIES:
        pre = "FP_CUSM_W_" if c == "TR" else "FP_CUSA_W_"
        ids = [pre + m for m in codes + ["ANY"]] + ["MA_MSTA_W_UNI", "SX_LSEX_W_NSX", "SX_LSEX_W_4WK", "SX_LSEX_W_1YR",
                                                    "FP_CUSA_W_ANY", "SX_LSEX_W_UNW"]
        d = api(list(dict.fromkeys(ids)), c)
        d = d[(d.CharacteristicCategory == "Age (5-year groups)") & d.CharacteristicLabel.isin(AGES)]
        p = d.pivot_table(index=["SurveyYear", "CharacteristicLabel"], columns="IndicatorId", values="Value", aggfunc="first")
        for (y, a), v in p.iterrows():
            union = v.get("MA_MSTA_W_UNI")
            k = union / 100 if c == "TR" else 1
            r = dict(code=c, year=y, age=a, union=union, never=v.get("SX_LSEX_W_NSX"), sex4=v.get("SX_LSEX_W_4WK"),
                     sex1y=(v.get("SX_LSEX_W_4WK", float("nan")) + v.get("SX_LSEX_W_1YR", float("nan"))) if c != "TR" else union,
                     any=k * v[pre + "ANY"], any_union=v[pre + "ANY"] if c == "TR" else float("nan"),
                     check=v.get("FP_CUSA_W_ANY") if c == "TR" else float("nan"), n=v.get("SX_LSEX_W_UNW"))
            for m, parts in METHODS.items():
                r[m] = k * sum(0 if pd.isna(v.get(pre + x)) else v.get(pre + x) for x in parts)
            rows.append(r)
    rows += [dict(code="CO", year=2025, age=a, never=v[0], sex4=v[1], sex1y=v[1] + v[2], union=v[3]) for a, v in CO_2025.items()]
    for a, v in TR_2018.items():
        k = v[-1] / 100
        rows.append(dict(code="TR", year=2018, age=a, union=v[-1], sex1y=v[-1], any=k * v[0], any_union=v[0],
                         **{m: k * x for m, x in zip(METHODS, v[1:7])}))
    d = pd.DataFrame(rows)
    d["using"], d["not_using"] = d["any"], d.sex1y - d["any"]
    return d[d.year >= 1990].sort_values(["code", "age", "year"])


def lines(x, series, title, name, ytitle="% of women"):
    fig = make_subplots(1, 3, subplot_titles=[f"Women {a}" for a in AGES.values()], shared_yaxes=True, horizontal_spacing=0.06)
    for m, (n, c) in series.items():
        for i, a in enumerate(AGES, 1):
            g = x[(x.age == a) & x[m].notna()]
            fig.add_scatter(x=g.year, y=g[m], mode="lines+markers", name=n, legendgroup=m, showlegend=i == 1, row=1, col=i,
                            line=dict(color=c, width=2.5), marker=dict(size=7),
                            hovertemplate=n + ", %{x}: %{y:.1f}%<extra></extra>")
    fig.update_yaxes(rangemode="tozero", ticksuffix="%")
    fig.update_yaxes(title=ytitle, col=1)
    fig.update_xaxes(tickvals=sorted(x.year.unique()), tickangle=-45, showgrid=False)
    fig.update_xaxes(title="Survey year", col=2)
    fig.update_layout(title=title, template="plotly_white", margin=dict(t=80, l=60, r=20, b=160),
                      legend=dict(orientation="h", yref="container", y=0.01, yanchor="bottom", x=0))
    write_html(fig, OUT / f"{name}.html", log=False)


def stacked_turkey(x):
    """Married not using, married using and not married: 100% of women at each survey."""
    x = x.assign(not_married=100 - x.union)
    series = {"not_using": ("Married, not using", "#b2182b"), "using": ("Married, using a method", "#1b7837"),
              "not_married": ("Not married", "#bdbdbd")}
    fig = make_subplots(1, 3, subplot_titles=[f"Women {a}" for a in AGES.values()], shared_yaxes=True, horizontal_spacing=0.06)
    for m, (n, c) in series.items():
        for i, a in enumerate(AGES, 1):
            g = x[x.age == a]
            fig.add_scatter(x=g.year, y=g[m], mode="lines", stackgroup="s", name=n, legendgroup=m, showlegend=i == 1, row=1, col=i,
                            fillcolor=c, line=dict(color="white", width=0 if m == "not_married" else 2),
                            hovertemplate=n + ", %{x}: %{y:.1f}%<extra></extra>")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    fig.update_yaxes(title="% of women", col=1)
    years = sorted(x.year.unique())
    fig.update_xaxes(tickvals=years, tickangle=-45, showgrid=False, range=[years[0], years[-1]])
    fig.update_xaxes(title="Survey year", col=2)
    fig.update_layout(title="Women by marriage and contraception, Turkey", template="plotly_white",
                      margin=dict(t=80, l=60, r=20, b=160),
                      legend=dict(orientation="h", yref="container", y=0.01, yanchor="bottom", x=0, traceorder="reversed"))
    write_html(fig, OUT / "turkey_marriage_contraception.html", log=False)


def plots(d):
    for c, n in COUNTRIES.items():
        x, low = d[d.code == c], n.lower()
        sex = {"never": ("Never had sex", "#7f7f7f"), "sex4": ("Had sex in past 4 weeks", "#b2182b"), "union": ("In a union", "#1f5fa8")}
        if c == "TR":
            stacked_turkey(x)
            ex = {"using": ("Married, using a method", "#1b7837"), "not_using": ("Married, not using", "#b2182b")}
        else:
            lines(x, sex, f"Sex and unions, {n}", f"{low}_sex")
            ex = {"using": ("Had sex in past year, using a method", "#1b7837"), "not_using": ("Had sex in past year, not using", "#b2182b")}
        u = x[x["any"].notna()]
        lines(u, {m: (m, COLORS[m]) for m in METHODS}, f"Contraception used, all women, {n}", f"{low}_contraception")
        lines(u, ex, f"Women using and not using contraception, {n}", f"{low}_exposure")


def compare(d):
    b = pd.read_csv(OUT / "births_by_intention_dhs.csv")
    b = b[(b.window == 3) | ((b.code == "TR") & (b.year == 2018))].assign(age=lambda t: t.age.replace({"<20": "15-19"}))
    m = d.merge(b[["code", "year", "age", "rate", "intended", "unintended"]], on=["code", "year", "age"], how="left")
    m["per_union"] = m.rate / (m.union / 100)
    return m


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    m = compare(d)
    m.to_csv(OUT / "sex_contraception_dhs.csv", index=False, float_format="%.4g", encoding="utf-8", lineterminator="\n")
    plots(d)
    t = m[m.code == "TR"]
    print("Turkey all-women use, product against published:", t[t.check.notna()][["year", "age", "any", "check"]].round(1).values.tolist())
    for c, y0, y1 in (("PH", 2003, 2017), ("PH", 2017, 2022), ("PH", 2003, 2013), ("CO", 2005, 2015), ("CO", 2015, 2025), ("TR", 1998, 2003), ("TR", 2003, 2013), ("TR", 2013, 2018)):
        for a in AGES:
            p, q = (m[(m.code == c) & (m.year == y) & (m.age == a)].iloc[0] for y in (y0, y1))
            print(c, y0, y1, a, {k: f"{p[k]:.1f}>{q[k]:.1f} ({100 * (q[k] / p[k] - 1):.0f}%)" for k in
                                 ("rate", "intended", "unintended", "union", "never", "sex4", "sex1y", "any", "not_using", "per_union") if pd.notna(p[k])})
