"""Europe, census 2021: who people aged 20-39 live with, by education, sex and five-year age, from Eurostat.

  cens_21fe_r2   family status: in a couple (CPL), child living with a parent (CH_PAR), lone parent (PAR1)
  cens_21he_r2   household status: living alone (P1)
  https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<table>?geoLevel=country&sex=F&age=Y25-29

Shares are of all residents at that level of education. Someone in a couple isn't counted as living with parents, whoever else is in the home.
Left out: Liechtenstein (too few people), and Latvia and Slovakia, where 22% and 18% of all women aged 25-29 are lone parents, against 9% or
less elsewhere, which suggests unmarried couples were missed. Ireland has no figure for living alone: 3-4% at 25-29, with 28% neither in a family nor alone.

Outputs: analysis/NSO/outputs/living_arrangements_by_education_census.csv and _{parents,alone,partner,share}.html; prints the docs' table.
"""

import itertools
import json
import sys
import urllib.request

import pandas as pd
import plotly.graph_objects as go

from common.paths import data_dir, outputs_dir
from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID
from common.plotting import write_html

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
CACHE = data_dir("NSO") / "living_arrangements" / "eurostat" / "census_2021_by_education.csv"
NAME = "living_arrangements_by_education_census"
SEXES = {"F": "Women", "M": "Men"}
AGES = ["25-29", "30-34", "35-39", "20-24"]
LEVEL = {"ED0": "low", "ED1": "low", "ED2": "low", "ED3": "medium", "ED4": "medium", "ED5": "high", "ED6": "high", "ED7": "high", "ED8": "high",
         "TOTAL": "all", "UNK": "unknown", "NAP": "unknown"}
LABEL = {"low": ("Below upper secondary", EDU_LOW), "medium": ("Upper secondary", EDU_LOWER_MID), "high": ("Tertiary", EDU_HIGH)}
MEASURES = {"parents": "Living with parents", "alone": "Living alone", "partner": "Living with a partner", "share": "Share at each level of education"}
LEFT_OUT = ["Latvia", "Slovakia", "Liechtenstein"]
NAMES = {"Türkiye": "Turkey"}
MIN_N = 500  # people at a level of education, below which a point is left out


def fetch():
    rows = []
    for table, sex, age in itertools.product(["cens_21fe_r2", "cens_21he_r2"], SEXES, AGES):
        with urllib.request.urlopen(f"{API}{table}?lang=en&geoLevel=country&sex={sex}&age=Y{age}", timeout=120) as r:
            j = json.load(r)
        cats = [sorted(j["dimension"][d]["category"]["index"], key=j["dimension"][d]["category"]["index"].get) for d in j["id"]]
        names = j["dimension"]["geo"]["category"]["label"]
        for i, c in enumerate(itertools.product(*cats)):
            k = dict(zip(j["id"], c))
            rows.append(dict(table=table, country=names[k["geo"]], sex=sex, age=age, isced=k["isced11"], status=k["hhstatus"], value=j["value"].get(str(i))))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(CACHE, index=False)


def load():
    if not CACHE.exists():
        fetch()
    d = pd.read_csv(CACHE)
    d = d[~d.country.isin(LEFT_OUT)].assign(edu=lambda x: x.isced.map(LEVEL), sex=lambda x: x.sex.map(SEXES), country=lambda x: x.country.replace(NAMES))
    w = d.groupby(["table", "country", "sex", "age", "edu", "status"]).value.sum(min_count=1).unstack()
    f, h = w.loc["cens_21fe_r2"], w.loc["cens_21he_r2"]
    s = pd.DataFrame({"parents": 100 * f.CH_PAR / f.TOTAL, "alone": 100 * h.P1 / h.TOTAL, "partner": 100 * f.CPL / f.TOTAL, "n": f.TOTAL})
    n = s.n.unstack("edu")
    s["share"] = (n[list(LABEL)].div(n[list(LABEL)].sum(axis=1), axis=0) * 100).stack()
    s["unknown"] = (100 * n.unknown / n["all"]).reindex(s.index.droplevel("edu")).to_numpy()
    s = s.reset_index()
    s.loc[s.country == "Ireland", "alone"] = float("nan")
    return s


def chart(s, m):
    views = list(itertools.product(SEXES.values(), AGES))
    fig, order = go.Figure(), {}
    for v, (sex, age) in enumerate(views):
        x = s[(s.sex == sex) & (s.age == age) & s.edu.isin(LABEL) & (s.n >= MIN_N)].dropna(subset=[m])
        high = x[x.edu == "high"].set_index("country")[m]
        order[v] = high.sort_values().index.tolist()
        seg = x.groupby("country")[m].agg(["min", "max"]).reindex(order[v])
        fig.add_trace(go.Scatter(x=[a for lo, hi in seg.to_numpy() for a in (lo, hi, None)], y=[c for c in seg.index for _ in range(3)], mode="lines",
                                 line=dict(color="#cccccc", width=2), hoverinfo="skip", showlegend=False, visible=v == 0))
        for e, (label, color) in LABEL.items():
            y = x[x.edu == e]
            fig.add_trace(go.Scatter(x=y[m], y=y.country, mode="markers", name=label, marker=dict(color=color, size=9), visible=v == 0,
                                     hovertemplate=f"%{{y}}, {sex.lower()} {age.replace('-', '–')}, {label.lower()}: %{{x:.1f}}%<extra></extra>"))
    per = 1 + len(LABEL)
    buttons = [dict(label=f"{sex} {age.replace('-', '–')}", method="update",
                    args=[{"visible": [i // per == v for i in range(per * len(views))]}, {"yaxis.categoryarray": order[v]}]) for v, (sex, age) in enumerate(views)]
    top = s[s.edu.isin(LABEL) & (s.n >= MIN_N)][m].max()
    fig.update_layout(template="plotly_white", title=dict(text=f"{MEASURES[m]}, census 2021", x=0.01), height=800, margin=dict(t=110, l=110, r=20, b=40),
                      legend=dict(orientation="h", x=0.25, y=1.02, yanchor="bottom"), hovermode="closest",
                      updatemenus=[dict(buttons=buttons, x=0, xanchor="left", y=1.02, yanchor="bottom")])
    fig.update_xaxes(ticksuffix="%", range=[0, min(100, top + 3)])
    fig.update_yaxes(categoryorder="array", categoryarray=order[0], dtick=1)
    write_html(fig, outputs_dir("NSO") / f"{NAME}_{m}.html")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s = load()
    s.round(2).to_csv(outputs_dir("NSO") / f"{NAME}.csv", index=False)
    for m in MEASURES:
        chart(s, m)
    for sex in SEXES.values():
        print(f"\n**{sex} aged 25–29**\n\n| Country | With parents | Alone | With a partner | Share of group |\n|---|--:|--:|--:|--:|")
        for c, x in s[(s.sex == sex) & (s.age == "25-29") & (s.n >= MIN_N)].groupby("country"):
            x = x.set_index("edu").reindex(list(LABEL))
            print(f"| {c} | " + " | ".join(" / ".join("–" if pd.isna(v) else f"{v:.0f}" for v in x[m]) for m in ("parents", "alone", "partner", "share")) + " |")


if __name__ == "__main__":
    main()
