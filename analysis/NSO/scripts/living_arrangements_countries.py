"""Where 25-34-year-olds live, by country: with a partner, with their parents, alone, or other.

Joins living_arrangements_nso.csv (Finland, Netherlands, US CPS; living_arrangements_nso.py) with the
regional extractions in analysis/NSO/scripts/living_arrangements/ (run those first; URLs and category
mappings are in their docstrings). One source per country, chosen in SERIES.

The living arrangements charts join the yearly values: under half the series have 20 of them, and under a tenth
pass both noise tests in AGENTS.md. living_with_parents_europe.html is smoothed, as most of its series have 20.
Lines are cut at changes of method: BREAKS, and the breaks Eurostat flags.

Outputs (analysis/NSO/outputs/):
  living_arrangements_countries.csv                   the series drawn, %
  living_arrangements_countries_change.csv            change in points, 2010 (or first year after) to latest
  living_arrangements_countries_{women,men,both}.html one panel per country
  living_with_parents_europe.html                     share living with parents, EU-SILC (UK: ONS)
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import LIVING_COLORS, SEX_COLORS
from common.plotting import write_html
from common.smooth import trend_traces

OUTDIR = outputs_dir("NSO")
CATS = ["partner", "parents", "alone", "other"]
LABELS = {"partner": "With a partner", "parents": "With parents", "alone": "Alone", "other": "Other"}
BASE_YEAR = 2010

# country: (file, text in `source`, age band, years left out)
SERIES = {
    "Finland": ("nso", "", "25-34", ()),
    "Sweden": ("nordic_baltic", "HushallT07", "25-34", ()),
    "Netherlands": ("nso", "", "25-34", ()),
    "France": ("western", "MEN7", "25-34", ()),
    "Austria": ("western", "Mikrozensus", "25-29", ()),
    "Ireland": ("anglo", "CSO", "25-34", ()),
    "Italy": ("south_east_europe", "Labour Force Survey", "25-34", ()),
    "Spain": ("south_east_europe", "Activa", "25-34", (2026,)),  # 2026 is one quarter
    "Slovenia": ("south_east_europe", "05E3002S", "25-34", ()),
    "US": ("nso", "", "25-34", ()),
    "Canada": ("anglo", "98-10-0134", "25-34", ()),
    "New Zealand": ("anglo", "CEN23", "25-34", ()),
    "Mexico": ("latam_other", "", "25-34", (2008,)),  # relationship rules differ in 2008
    "Brazil": ("latam_other", "", "25-34", ()),
    "Argentina": ("latam_other", "", "25-34", ()),
    "Chile": ("latam_other", "", "25-34", ()),
    "Colombia": ("latam_other", "", "25-34", ()),
    "Peru": ("latam_other", "", "25-34", ()),
    "Japan": ("asia", "census", "25-34", ()),
    "Singapore": ("asia", ("(Census)", "(General Household Survey)"), "25-34", ()),
}
BOTH = {
    "Germany": ("western", "by Lebensform", "25-34", ()),
    "England and Wales": ("anglo", "Census", "25-34", ()),
    "South Korea": ("asia", "young people release", "19-34", ()),
}
# First year of a new method: the line is cut before it.
BREAKS = {"Italy": (2021,), "Spain": (2021,), "Austria": (2021,), "Brazil": (2012,), "Mexico": (2016,),
          "Argentina": (2016,), "Chile": (2022,), "Colombia": (2022,), "Germany": (2011, 2016, 2017, 2020, 2021),
          "South Korea": (2015,)}


def read(name):
    f = "living_arrangements_nso.csv" if name == "nso" else f"living_arrangements_{name}.csv"
    d = pd.read_csv(OUTDIR / f)
    return d.assign(age=d.age.astype(str), source=d.source if "source" in d else "", flag=d.flag if "flag" in d else None)


def load(series, sexes):
    files, out = {}, []
    for c, (name, src, age, skip) in series.items():
        d = files.setdefault(name, read(name))
        d = d[(d.country == c) & (d.age == age) & d.sex.isin(sexes) & ~d.year.isin(skip)]
        if src:
            texts = (src,) if isinstance(src, str) else src
            d = d[d.source.map(lambda s: any(t in s for t in texts))]
        d = d.dropna(subset=CATS)
        assert len(d) and not d.duplicated(["sex", "year"]).any(), c
        assert ((d[CATS].sum(axis=1) - 100).abs() < 0.6).all(), c
        out.append(d[["country", "sex", "age", "year"] + CATS + ["source"]])
    return pd.concat(out, ignore_index=True).sort_values(["country", "sex", "year"], kind="stable")


def change(d):
    rows = []
    for (c, s), g in d.groupby(["country", "sex"], sort=False):
        if c == "Singapore":  # censuses only; the household survey in 2015 and 2025 is another method
            g = g[g.year.isin([2010, 2020])]
        if c == "Brazil":  # PNAD Contínua only
            g = g[g.year >= 2012]
        g = g[g.year >= BASE_YEAR].sort_values("year")
        a, b = g.iloc[0], g.iloc[-1]
        rows.append({"country": c, "sex": s, "age": a.age, "base": a.year, "latest": b.year,
                     **{f"{k}_base": a[k] for k in CATS}, **{f"{k}_latest": b[k] for k in CATS},
                     **{f"d_{k}": b[k] - a[k] for k in CATS}})
    return pd.DataFrame(rows)


def cut(x, y, breaks):
    """Lists with a gap before each break."""
    xs, ys = [], []
    for i, (a, b) in enumerate(zip(x, y)):
        if i and any(x[i - 1] < k <= a for k in breaks):
            xs.append(None)
            ys.append(None)
        xs.append(a)
        ys.append(b)
    return xs, ys


def grid(names, ncol, row_height, top=95):
    nrow = -(-len(names) // ncol)
    height = row_height * nrow + top + 40
    fig = make_subplots(rows=nrow, cols=ncol, subplot_titles=names, shared_yaxes=True,
                        horizontal_spacing=0.02, vertical_spacing=48 / (row_height * nrow))
    fig.update_annotations(font_size=12)
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=45, r=10, t=top, b=40),
                      legend=dict(orientation="h", x=0, y=1 + 28 / (row_height * nrow), yanchor="bottom"))
    return fig, [(i // ncol + 1, i % ncol + 1) for i in range(len(names))]


def plot(d, title, ncol=4):
    order = list(dict.fromkeys(d.country))
    ages = d.groupby("country").age.first()
    fig, cells = grid([c if ages[c] == "25-34" else f"{c} ({ages[c]})" for c in order], ncol, 190)
    for i, (c, (r, k)) in enumerate(zip(order, cells)):
        g = d[d.country == c].sort_values("year")
        for cat in CATS:
            x, y = cut(g.year.tolist(), g[cat].round(1).tolist(), BREAKS.get(c, ()))
            fig.add_trace(go.Scatter(x=x, y=y, name=LABELS[cat], legendgroup=cat, showlegend=i == 0,
                                     mode="lines+markers", marker_size=4, line=dict(color=LIVING_COLORS[cat], width=1.8),
                                     hovertemplate=f"{c}, {LABELS[cat].lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"),
                          row=r, col=k)
    fig.update_yaxes(range=[0, 76], dtick=20, ticksuffix="%")
    fig.update_xaxes(range=[1995, 2027], dtick=10, tick0=2000, showticklabels=True)
    fig.update_layout(title=dict(text=title, x=0.01, y=0.99, yanchor="top"))
    return fig


def parents_europe():
    e = pd.read_csv(OUTDIR / "living_arrangements_eurostat_census.csv")
    e = e[e.source.str.contains("ilc_lvps08") & (e.country != "United Kingdom")]
    u = pd.read_csv(OUTDIR / "living_arrangements_anglo.csv")
    u = u[(u.country == "United Kingdom") & u.source.str.contains("living with their parents")]
    d = pd.concat([e, u], ignore_index=True)
    d = d[(d.age == "25-34") & d.sex.isin(["Women", "Men"])].dropna(subset=["parents"])
    d = d[~((d.country == "Türkiye") & (d.year == 2022))]  # published as 0
    n = d.groupby("country").year.agg(["nunique", "max"])
    keep = n[(n["nunique"] >= 8) & (n["max"] >= 2019)].index
    return d[d.country.isin(keep) & (d.year >= 2003)]


def plot_parents(d):
    last = d[d.sex == "Women"].sort_values("year").groupby("country").parents.last().sort_values()
    fig, cells = grid(list(last.index), 6, 150)
    for i, (c, (r, k)) in enumerate(zip(last.index, cells)):
        for sex in ["Women", "Men"]:
            g = d[(d.country == c) & (d.sex == sex)]
            dots, line = trend_traces(g.year, g.parents.round(1), name=sex, color=SEX_COLORS[sex.lower()], showlegend=i == 0,
                                      width=1.8, breaks=g[g.flag.notna()].year.tolist(),
                                      hovertemplate=f"{c}, {sex.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>")
            fig.add_traces([dots.update(marker_size=4), line], rows=r, cols=k)
    fig.update_yaxes(range=[0, 100], dtick=25, ticksuffix="%")
    fig.update_xaxes(range=[2002, 2026], dtick=10, tick0=2000, showticklabels=True)
    fig.update_layout(title=dict(text="Share of 25–34-year-olds living with their parents", x=0.01, y=0.99, yanchor="top"))
    return fig


if __name__ == "__main__":
    d, both = load(SERIES, ["Women", "Men"]), load(BOTH, ["Both"])
    order = {c: i for i, c in enumerate([*SERIES, *BOTH])}
    a = pd.concat([d, both]).sort_values("country", key=lambda s: s.map(order), kind="stable")
    a.round(2).to_csv(OUTDIR / "living_arrangements_countries.csv", index=False)
    ch = change(a)
    ch.round(2).to_csv(OUTDIR / "living_arrangements_countries_change.csv", index=False)
    for sex in ["Women", "Men"]:
        write_html(plot(a[a.sex == sex], f"{sex} aged 25–34 by where they live"),
                   OUTDIR / f"living_arrangements_countries_{sex.lower()}.html")
    write_html(plot(a[a.sex == "Both"], "Women and men aged 25–34 by where they live", ncol=3),
               OUTDIR / "living_arrangements_countries_both.html")
    p = parents_europe()
    write_html(plot_parents(p), OUTDIR / "living_with_parents_europe.html")
    f = lambda v: f"{v:+.1f}".replace("-", "−")
    for sex in ["Women", "Men", "Both"]:
        print(f"\n{sex}")
        for _, r in ch[ch.sex == sex].iterrows():
            band = "" if r.age == "25-34" else f" ({r.age.replace('-', '–')})"
            print(f"| {r.country}{band} | {r.base}–{r.latest} | {r.partner_base:.0f} | {r.partner_latest:.0f} | "
                  + " | ".join(f(r[f"d_{k}"]) for k in CATS) + " |")
    print("\nWith parents, Europe")
    p = p[p.year >= BASE_YEAR].sort_values("year").groupby(["country", "sex"]).agg(
        base=("year", "first"), latest=("year", "last"), a=("parents", "first"), b=("parents", "last")).unstack()
    for c, r in p.iterrows():
        years = f"{r['base']['Women']:.0f}–{r['latest']['Women']:.0f}"
        print(f"| {c} | {years} | " + " | ".join(f"{r[k][s]:.0f}" for s in ["Women", "Men"] for k in "ab") + " |")
