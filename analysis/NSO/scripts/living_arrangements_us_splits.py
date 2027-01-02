"""Charts of US people aged 25-34 by who they live with: by race and ethnicity with education, by birthplace, by size of
metropolitan area, and living with parents against rent across metropolitan areas. From living_arrangements/us_splits.py, run first.

Nothing is smoothed: with 15 points from a very large sample the yearly movement is mostly real. 2014 and 2020 are missing and joined across.

Writes analysis/NSO/outputs/living_arrangements_us_{origin_parents,origin_partner,birthplace,origin_share,metro_size_parents,
metro_size_partner,metro_size_share,rent_level,rent_change}.html and prints the docs' tables.
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import edu_colors
from common.plotting import write_html, y_limits_switch

OUT = outputs_dir("NSO")
PRE = "living_arrangements_us_"
SEXES = {2: "Women", 1: "Men"}
EDU = {"low": "Below upper secondary", "medium": "Upper secondary", "high": "Tertiary"}
ORIGINS = ["Hispanic", "Black", "White", "Asian"]
BORN = {False: "Born in the US", True: "Born abroad"}
SIZES = ["Outside metropolitan areas", "Under 1 million", "1 to 5 million", "5 million or more"]
SIZE_COLORS = dict(zip(SIZES, ["#54a24b", "#4c78a8", "#f58518", "#b279a2"]))
BORN_COLORS = {"Born in the US": "#4c78a8", "Born abroad": "#e45756"}
ORIGIN_COLORS = dict(zip(ORIGINS, ["#e45756", "#4c78a8", "#8c8c8c", "#54a24b"]))
NAMES = {"parents": "Living with parents", "partner": "Living with a partner"}
MIN_N = 100
LABELS = "^(?:New York|Los Angeles|Dallas|Miami|Washington|Riverside)"


def gap(g, col):
    g = g[g.n >= MIN_N].sort_values("year")
    x, y = [], []
    for a, b in zip(g.year, g[col]):
        if x and a - x[-1] > 3:
            x.append(a - 1)
            y.append(None)
        x.append(int(a))
        y.append(round(b, 1))
    return x, y


def grid(d, panel, panels, line, lines, colors, col, title, file, cols=None):
    """A panel for each of panels (value: label), a line for each of lines, and a dropdown for women and men."""
    cols = cols or len(panels)
    rows = -(-len(panels) // cols)
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=list(panels.values()), horizontal_spacing=0.05, vertical_spacing=0.13)
    data = {s: [gap(d[(d.sex == s) & (d[panel] == p) & (d[line] == k)], col) for p in panels for k in lines] for s in SEXES}
    traces = [(i, p, k) for i, p in enumerate(panels) for k in lines]
    for (i, p, k), (x, y) in zip(traces, data[2]):
        fig.add_trace(go.Scatter(x=x, y=y, name=lines[k], legendgroup=lines[k], showlegend=i == 0, mode="lines+markers", marker_size=5,
                                 line=dict(color=colors[lines[k]], width=2), hovertemplate=f"{panels[p]}, {lines[k]}, %{{x}}: %{{y:.1f}}%<extra></extra>"),
                      row=i // cols + 1, col=i % cols + 1)
    height = 250 * rows + 150
    both = go.Figure(fig)  # limits cover women and men
    for t, (x, y) in zip(both.data, data[2]):
        t.y = tuple([v for v in y] + [v for v in data[1][list(data[2]).index((x, y))][1]])
    y_limits_switch(both, y=1 + 76 / (height - 150))
    for a in both.layout:
        if a.startswith("yaxis"):
            fig.layout[a].range = both.layout[a].range
    pick = dict(buttons=[dict(label=SEXES[s], method="update", args=[{"x": [x for x, _ in data[s]], "y": [y for _, y in data[s]]},
                                                                  {"title.text": f"{title}, {SEXES[s].lower()} aged 25–34, US"}]) for s in SEXES],
                active=0, x=0, xanchor="left", y=1 + 42 / (height - 150), yanchor="bottom")
    fig.update_yaxes(ticksuffix="%", showticklabels=True)
    fig.update_xaxes(range=[2007, 2025], tickvals=[2010, 2015, 2020], tickangle=0)
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", height=height, margin=dict(t=120, r=15, l=45, b=30), hovermode="closest",
                      title=dict(text=f"{title}, women aged 25–34, US", x=0.01, y=1 - 16 / height, yanchor="top", font_size=16),
                      legend=dict(orientation="h", x=0.14, y=1 + 40 / (height - 150), yanchor="bottom"),
                      updatemenus=[pick, *both.layout.updatemenus])
    write_html(fig, OUT / f"{PRE}{file}.html")


def scatter(m, x, y, xt, yt, title, file, zero):
    """A bubble for each metropolitan area, with the population-weighted line."""
    k, c = np.polyfit(m[x], m[y], 1, w=np.sqrt(m["pop"]))
    ends = np.array([m[x].min(), m[x].max()])
    fig = go.Figure([go.Scatter(x=m[x].round(1), y=m[y].round(1), mode="markers", showlegend=False, text=m.name.str.replace(",.*", "", regex=True),
                                marker=dict(size=np.sqrt(m["pop"]) / 90 + 4, color="#1c9099", opacity=0.55, line=dict(width=0.5, color="white")),
                                hovertemplate="%{text}<br>" + f"{xt}: %{{x}}<br>{yt}: %{{y}}<extra></extra>"),
                     go.Scatter(x=ends, y=k * ends + c, mode="lines", showlegend=False, hoverinfo="skip", line=dict(color="#555555", width=1.5, dash="dash"))])
    for _, r in m[m.name.str.contains(LABELS)].iterrows():
        fig.add_annotation(x=r[x], y=r[y], text=r["name"].split("-")[0].split(",")[0], showarrow=False, yshift=-16, font_size=11)
    if zero:
        fig.add_hline(y=0, line=dict(color="#999999", width=1))
    fig.update_xaxes(title=xt)
    fig.update_yaxes(title=yt, **({} if zero else {"rangemode": "tozero"}))
    fig.update_layout(template="plotly_white", height=480, margin=dict(t=50, r=15, l=60, b=50),
                      title=dict(text=title, x=0.01, font_size=16))
    write_html(fig, OUT / f"{PRE}{file}.html")


def means(d, keys, base, late=(2022, 2023, 2024)):
    """Mean of the yearly shares in the base and latest years, and the 95% interval of the change."""
    f = lambda ys: d[d.year.isin(ys)].assign(**{f"v_{c}": lambda t, c=c: t[c] * (100 - t[c]) / t.n_eff for c in NAMES}).groupby(keys, observed=True)
    a, b = f(base), f(late)
    r = {}
    for c in NAMES:
        r[c], r[f"{c}_1"] = a[c].mean(), b[c].mean()
        r[f"{c}_ci"] = 1.96 * np.sqrt(a[f"v_{c}"].sum() / a.size() ** 2 + b[f"v_{c}"].sum() / b.size() ** 2)
    return pd.DataFrame(r)


def cell(r, c):
    return f"{r[c]:.0f} → {r[c + '_1']:.0f} ({round(r[c + '_1'] - r[c]) or 0:+d} ± {max(r[c + '_ci'], 0.5):.0f})".replace("-", "−").replace("(+0", "(0")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    o, b, z, m = (pd.read_csv(OUT / f"{PRE}{n}.csv", dtype={"metro": str}) for n in ("origin", "birthplace", "metro_size", "metros"))
    lab = {k: k for k in ORIGINS}
    for c in NAMES:
        grid(o, "origin", lab, "edu", EDU, edu_colors(EDU.values()), c, NAMES[c], f"origin_{c}")
        grid(z, "edu", EDU, "size", {s: s for s in SIZES}, SIZE_COLORS, c, NAMES[c], f"metro_size_{c}")
    b["panel"] = b.origin
    grid(b, "panel", lab, "abroad", BORN, BORN_COLORS, "parents", NAMES["parents"], "birthplace")
    # shares of each education level
    so = o.copy()
    so["share"] = 100 * so.w / so.groupby(["year", "sex", "edu"]).w.transform("sum")
    grid(so, "edu", EDU, "origin", lab, ORIGIN_COLORS, "share", "Race and ethnicity at each level of education", "origin_share")
    sb = b.copy()
    sb["share"] = 100 * sb.w / sb.groupby(["year", "sex"]).w.transform("sum")
    sz = z.copy()
    sz["share"] = 100 * sz.w / sz.groupby(["year", "sex", "edu"]).w.transform("sum")
    grid(sz, "edu", EDU, "size", {s: s for s in SIZES}, SIZE_COLORS, "share", "Size of area at each level of education", "metro_size_share")

    w = m.pivot(index="metro", columns="late")
    w = w[w.n.min(axis=1) >= 300].dropna()
    t = pd.DataFrame({"name": w["name"][True], "pop": w["pop"][True], "parents": w.parents[True], "rent_share": w.rent_share[True],
                      "growth": 100 * (w.rent[True] / w.rent[False] - 1), "change": w.parents[True] - w.parents[False]})
    scatter(t, "rent_share", "parents", "Yearly rent as % of median income at 25–34", "% living with parents",
            "Living with parents and rent by metropolitan area, ages 25–34, 2022–24", "rent_level", False)
    scatter(t, "growth", "change", "Rise in median rent, %", "Change in % living with parents",
            "Change in living with parents and rise in rent, ages 25–34, 2012–13 to 2022–24", "rent_change", True)

    early, metro0 = (2009, 2010, 2011), (2012, 2013)
    for s, name in SEXES.items():
        print(f"\n**{name} aged 25–34, by race, ethnicity and education**\n\n| Group | Education | With parents | With a partner |\n|---|---|--:|--:|")
        r = means(o[(o.sex == s)], ["origin", "edu"], early)
        for g in ORIGINS:
            for e, l in {"all": "All", **EDU}.items():
                print(f"| {g} | {l} | {cell(r.loc[(g, e)], 'parents')} | {cell(r.loc[(g, e)], 'partner')} |")
    print("\n**By birthplace**\n\n| Group | Born | Women, with parents | Men, with parents | Share of all women aged 25–34 |\n|---|---|--:|--:|--:|")
    r = means(b, ["sex", "origin", "abroad"], early)
    sh = lambda ys: sb[(sb.sex == 2) & sb.year.isin(ys)].groupby(["origin", "abroad"]).share.mean()
    a0, a1 = sh(early), sh((2022, 2023, 2024))
    for g in ORIGINS:
        for k, l in BORN.items():
            print(f"| {g} | {l.replace('Born ', '').replace('in the', 'In the').replace('abroad', 'Abroad')} | {cell(r.loc[(2, g, k)], 'parents')} | {cell(r.loc[(1, g, k)], 'parents')} | {a0[(g, k)]:.0f} → {a1[(g, k)]:.0f} |")
    for s, name in SEXES.items():
        print(f"\n**{name} aged 25–34, by size of area and education**\n\n| Education | Area | With parents | With a partner | Share of group |\n|---|---|--:|--:|--:|")
        r = means(z[z.sex == s], ["edu", "size"], metro0)
        q = lambda ys: sz[(sz.sex == s) & sz.year.isin(ys)].groupby(["edu", "size"]).share.mean()
        a0, a1 = q(metro0), q((2022, 2023, 2024))
        for e, l in {"all": "All", **EDU}.items():
            for k in SIZES:
                print(f"| {l} | {k} | {cell(r.loc[(e, k)], 'parents')} | {cell(r.loc[(e, k)], 'partner')} | {a0[(e, k)]:.0f} → {a1[(e, k)]:.0f} |")
    print("\n| Metropolitan area | Rent, 2012–13 | Rent, 2022–24 | Rent as % of income | With parents, 2012–13 | With parents, 2022–24 |\n|---|--:|--:|--:|--:|--:|")
    for i in t.nlargest(15, "pop").index:
        g = w.loc[i]
        print(f"| {t.name[i]} | ${g.rent[False]:,.0f} | ${g.rent[True]:,.0f} | {g.rent_share[False]:.0f} → {g.rent_share[True]:.0f} | {g.parents[False]:.0f}% | {g.parents[True]:.0f}% |")
