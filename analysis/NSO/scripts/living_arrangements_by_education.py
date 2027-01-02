"""Charts of where people aged 25-39 live by education in 17 countries, from living_arrangements_by_education.csv
(living_arrangements/by_education.py, run that first) and, for Georgia and Armenia, ..._caucasus.csv (living_arrangements/caucasus.py): with parents, alone, with a partner, with a child, and the share of
people at each level. One panel per country; a dropdown picks sex and age.

Points from fewer than MIN_N people are left out. All the charts are treated alike: lines join the values. Under half the
series have 20 of them, and the noise tests in AGENTS.md are printed by --noise.

Writes analysis/NSO/outputs/living_arrangements_by_education_{parents,alone,partner,kid,share}.html and _change.csv, and
prints the rows of the docs' table.
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import edu_colors
from common.plotting import write_html
from common.smooth import noise_ratio

OUT = outputs_dir("NSO")
COUNTRIES = ["US", "Canada", "Puerto Rico", "Spain", "France", "Italy", "Mexico", "Guatemala", "Honduras", "Colombia", "Ecuador", "Peru", "Brazil",
             "Chile", "Argentina", "Georgia", "Armenia"]
LEVELS = {"low": "Below upper secondary", "medium": "Upper secondary", "high": "Tertiary"}
COLORS = edu_colors(LEVELS.values())
TITLES = {"parents": "Living with parents", "alone": "Living alone", "partner": "Living with a partner", "kid": "Living with a child",
          "share": "Share at each level of education"}
GROUPS = [(s, a) for a in ("25-34", "25-29", "30-34", "35-39") for s in ("Women", "Men")]
BREAKS = {"Puerto Rico": [2010], "Spain": [2021], "Argentina": [2016], "Colombia": [2022], "Brazil": [2012], "Chile": [2022], "Mexico": [2016], "Ecuador": [2018, 2021], "Georgia": [2017]}
BASE = {"Georgia": [2017, 2018, 2019], "Armenia": [2014, 2015, 2016], "Canada": [2011], "Puerto Rico": [2011], "Guatemala": [2010], "Honduras": [2010], "Ecuador": [2018, 2019], "Brazil": [2012], "Italy": [2013], "Chile": [2009, 2011], "France": [2011], "Mexico": [2010]}
LAST = {"Brazil": 1, "France": 1, "Chile": 1, "Mexico": 1, "Canada": 1, "Puerto Rico": 1, "Honduras": 1, "Guatemala": 2}  # survey years averaged at the end, otherwise 3
MIN_N = 100


def load():
    more = pd.read_csv(OUT / "living_arrangements_by_education_caucasus.csv")
    more["country"] = more.country.replace("Georgia IHS", "Georgia")  # another survey, 2009-2016: never compare across 2016/2017
    d = pd.concat([pd.read_csv(OUT / "living_arrangements_by_education.csv"), more[more.country.isin(["Georgia", "Armenia"])]], ignore_index=True)
    measures = ["partner", "parents", "alone", "kid"]
    d.loc[d.n < MIN_N, measures] = np.nan
    d.loc[d.country == "Brazil", "kid"] = np.nan  # only the survey that ended in 2012 shows whose children are whose
    return d


def line(d, country, sex, age, edu, measure):
    """x and y with a gap at each break."""
    g = d[(d.country == country) & (d.sex == sex) & (d.age == age) & (d.edu == edu)].dropna(subset=[measure]).sort_values("year")
    x, y = [], []
    for year, v in zip(g.year, g[measure]):
        if x and any(x[-1] < b <= year for b in BREAKS.get(country, [])):
            x.append(year - 0.5)
            y.append(None)
        x.append(int(year))
        y.append(round(v, 1))
    return x, y


def plot(d, measure):
    where = [c for c in COUNTRIES if d[d.country == c][measure].notna().any()]
    cols = 4 if len(where) > 6 else 3
    rows = -(-len(where) // cols)
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=where, horizontal_spacing=0.045, vertical_spacing=55 / (230 * rows + 10))
    data = {g: [line(d, c, *g, e, measure) for c in where for e in LEVELS] for g in GROUPS}
    i = 0
    for k, c in enumerate(where):
        for e, label in LEVELS.items():
            x, y = data[GROUPS[0]][i]
            fig.add_trace(go.Scatter(x=x, y=y, name=label, legendgroup=label, showlegend=k == 0, mode="lines+markers", line=dict(color=COLORS[label], width=2),
                                     marker=dict(size=4), hovertemplate=f"{c}, {label.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"),
                          row=k // cols + 1, col=k % cols + 1)
            i += 1
    title = lambda s, a: f"{TITLES[measure]}, {s.lower()} aged {a.replace('-', '–')}"
    top = 1.05 * max(v for g in GROUPS for _, y in data[g] for v in y if v is not None)  # the same for every group
    axes = sorted({"yaxis" + t.yaxis[1:] for t in fig.data})  # empty cells have axes too, which relayout fails on
    buttons = [dict(label=f"{s} {a.replace('-', '–')}", method="update",
                    args=[{"x": [x for x, _ in data[(s, a)]], "y": [y for _, y in data[(s, a)]]},
                          {"title.text": title(s, a)}]) for s, a in GROUPS]
    limits = [dict(label="Same y limits", method="relayout", args=[{f"{k}.range": [0, top] for k in axes}]),
              dict(label="Separate y limits", method="relayout", args=[{f"{k}.autorange": True for k in axes}])]
    height = 230 * rows + 150
    fig.update_yaxes(ticksuffix="%", range=[0, top], rangemode="tozero")
    fig.update_xaxes(range=[2002.5, 2026.9], tickvals=[2010, 2020], tickangle=0)
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title=dict(text=title(*GROUPS[0]), x=0.01, y=1 - 18 / height, yanchor="top"), height=height,
                      margin=dict(t=110, r=15, l=45, b=30), hovermode="closest",
                      legend=dict(orientation="h", x=0.2, y=1 + 34 / (height - 140), yanchor="bottom"),
                      updatemenus=[dict(buttons=buttons, active=0, x=0, xanchor="left", y=1 + 30 / (height - 140), yanchor="bottom"),
                                   dict(type="buttons", direction="right", buttons=limits, active=0, x=1, xanchor="right", font_size=11,
                                        y=1 + 72 / (height - 140), yanchor="bottom")])
    return fig


def change(d):
    """Mean of the base years (2009-11 unless BASE says otherwise) and of the latest years, with the change and its 95% interval."""
    rows = []
    for (c, s, a, e), g in d.groupby(["country", "sex", "age", "edu"]):
        base = g[g.year.isin(BASE.get(c, [2009, 2010, 2011]))]
        last = g[g.year.isin(sorted(d[d.country == c].year.unique())[-LAST.get(c, 3):])]
        r = dict(country=c, sex=s, age=a, edu=e, base_years=f"{base.year.min()}-{base.year.max()}", latest_years=f"{last.year.min()}-{last.year.max()}")
        for m in ("parents", "alone", "partner", "kid", "share"):
            r[m], r[f"{m}_latest"] = base[m].mean(skipna=False), last[m].mean(skipna=False)
            r[f"{m}_change"] = r[f"{m}_latest"] - r[m]
            if m != "share":
                var = lambda t: (t[m] * (100 - t[m]) / t.n_eff).sum() / len(t) ** 2
                r[f"{m}_ci"] = 1.96 * np.sqrt(var(base) + var(last))
        rows.append(r)
    return pd.DataFrame(rows)


def table(t, age="25-34"):
    f = lambda r, m, ci=True: "–" if r[m] != r[m] or r[f"{m}_latest"] != r[f"{m}_latest"] else (
        f"{r[m]:.0f} → {r[f'{m}_latest']:.0f} ({round(r[f'{m}_change']) or 0:+d}{f' ± {r[f'{m}_ci']:.0f}' if ci else ''})").replace("-", "−").replace("(+0", "(0")
    for s in ("Women", "Men"):
        print(f"**{s} aged {age.replace('-', '–')}**\n\n| Country | Education | With parents | Alone | With a partner | With a child | Share of group |\n|---|---|--:|--:|--:|--:|--:|")
        x = t[(t.sex == s) & (t.age == age)].set_index(["country", "edu"])
        for c in COUNTRIES:
            for e, label in LEVELS.items():
                if (c, e) in x.index:
                    r = x.loc[(c, e)]
                    ci = c not in ("US", "France")
                    print(f"| {c} | {label} | " + " | ".join(f(r, m, ci) for m in ("parents", "alone", "partner", "kid")) + f" | {f(r, 'share', False)} |")
        print()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    t = change(d)
    t.round(2).to_csv(OUT / "living_arrangements_by_education_change.csv", index=False)
    if "--noise" in sys.argv:
        for m in ("parents", "alone", "partner", "kid"):
            for a in ("25-34", "25-29"):
                top = d[d.age == a][m].max()
                r = [(noise_ratio(g.year, g[m], BREAKS.get(c, [])), noise_ratio(g.year, g[m], BREAKS.get(c, []), span=top))
                     for (c, s, e), g in d[d.age == a].dropna(subset=[m]).groupby(["country", "sex", "edu"]) if len(g) >= 8]
                print(m, a, len(r), "series; pass both tests:", sum(x >= 0.1 and y >= 0.02 for x, y in r))
    table(t)
    for m in TITLES:
        write_html(plot(d, m), OUT / f"living_arrangements_by_education_{m}.html")
