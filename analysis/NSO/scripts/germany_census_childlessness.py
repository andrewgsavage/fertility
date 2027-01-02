"""Germany: women without a child by age (Mikrozensus), never married and living alone by age (census).

Inputs, downloaded once to data/NSO/germany_children_born and data/NSO/germany_zensus:
  Destatis, Statistischer Bericht "Frauen nach Zahl der geborenen Kinder", Mikrozensus 2022, sheet csv-12612-02:
    share of women without a child by age in the 2008, 2012, 2016, 2018 and 2022 rounds
  Zensusdatenbank, through the JSON service behind its website (no login; default layout of each table):
    1000X-3011, 1000A-3022  residents by marital status, sex and 5-year age, 2011 and 2022
    1000X-4005, 1000A-4032  people in private households by household type, sex and 5-year age, 2011 and 2022

Outputs (analysis/NSO/outputs/):
  germany_childlessness_by_age.{csv,html}
  germany_census_by_age.csv
  germany_never_married_by_age.html, germany_living_alone_by_age.html
"""

import itertools
import json
import urllib.request

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

OUT = outputs_dir("NSO")
REPORT = ("https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Geburten/Publikationen/Downloads-Geburten/"
          "statistischer-bericht-frauen-zahl-geborene-Kinder-endergebnisse-5126106229005.xlsx?__blob=publicationFile&v=3")
ZENSUS = "https://ergebnisse.zensus2022.de/proxy/api/rest/tables/{}/data"
AGES = ["20–24", "25–29", "30–34", "35–39", "40–44"]
SEXES = {"GESW": "Women", "GESM": "Men"}
TOTAL = "%TOTAL%"
# measure: {year: (table, breakdown, category)}
MEASURES = {
    "never_married": {2011: ("1000X-3011", "FAMST2", "LEDIG"), 2022: ("1000A-3022", "FAMST1", "LEDIG")},
    "living_alone": {2011: ("1000X-4005", "HSHTP2", "HSH-EIN"), 2022: ("1000A-4032", "HSHTP2", "HSH-EIN")},
}


def fetch(folder, name, url):
    path = data_dir("NSO") / folder / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    return path


def childless():
    d = pd.read_excel(fetch("germany_children_born", "mz2022.xlsx", REPORT), sheet_name="csv-12612-02")
    d = d[(d.Gebiet.str.strip() == "Deutschland") & (d.Frauen.str.strip() == "Kinderlose")]
    d = d.assign(age=d.Alter.str.strip().str.replace(" - ", "–"), year=d.Jahr.astype(int),
                 childless_pct=d.Frauen_inProzent.astype(float))
    return d[d.age.isin(AGES)][["age", "year", "childless_pct"]].sort_values(["age", "year"])


def zensus(table):
    """National rows of a Zensusdatenbank table, one column per variable."""
    for d in json.loads(fetch("germany_zensus", f"{table}.json", ZENSUS.format(table)).read_bytes())["data"]:
        if "GEODL1" not in d["id"]:
            continue
        codes = [sorted(d["dimension"][i]["category"]["index"], key=d["dimension"][i]["category"]["index"].get)
                 for i in d["id"]]
        f = pd.DataFrame(itertools.product(*codes), columns=d["id"])
        return f.assign(n=d["value"])
    raise ValueError(f"{table}: no national figures")


def census():
    rows = []
    for measure, years in MEASURES.items():
        for year, (table, var, category) in years.items():
            d = zensus(table)
            for other in {"FAMST1", "FAMST2", "HSHTP2"} & set(d.columns) - {var}:
                d = d[d[other] == TOTAL]
            n = d.set_index(["GESCH1", "ALTGR1", var]).n
            for (code, sex), age in itertools.product(SEXES.items(), AGES):
                a = f"ALT0{age[:2]}B0{age[-2:]}"
                rows.append((measure, sex, age, year, 100 * n[code, a, category] / n[code, a, TOTAL], n[code, a, TOTAL]))
    return pd.DataFrame(rows, columns=["measure", "sex", "age", "year", "pct", "people"])


def lines(fig, d, value, text, **cell):
    first = not fig.data
    for age in AGES:
        s = d[d.age == age].sort_values("year")
        fig.add_trace(go.Scatter(
            x=s.year, y=s[value].round(1), name=age, legendgroup=age, showlegend=first, mode="lines+markers",
            line=dict(color=age_color(age), width=2), marker_size=6,
            hovertemplate=f"{text}, {age}, %{{x}}: %{{y}}%<extra></extra>"), **cell)


def style(fig, title, height, top=100):
    fig.update_yaxes(range=[0, top], ticksuffix="%")
    fig.update_layout(template="plotly_white", height=height, title=dict(text=title, x=0.01, y=0.98, yanchor="top"),
                      legend=dict(title_text="Age", orientation="h", x=0, y=1.1, yanchor="bottom"),
                      margin=dict(l=50, r=20, t=110, b=40))
    return fig


def plot_childless(d):
    fig = go.Figure()
    lines(fig, d, "childless_pct", "Without a child")
    fig.update_xaxes(tickvals=sorted(d.year.unique()))
    return style(fig, "Germany: women without a child, by age", 480)


def plot_census(d, title, top):
    fig = make_subplots(rows=1, cols=2, subplot_titles=list(SEXES.values()), shared_yaxes=True, horizontal_spacing=0.05)
    for col, sex in enumerate(SEXES.values(), 1):
        lines(fig, d[d.sex == sex], "pct", sex, row=1, col=col)
    fig.update_xaxes(tickvals=[2011, 2022], range=[2010, 2023])
    return style(fig, title, 480, top)


def main():
    c = childless()
    c.to_csv(OUT / "germany_childlessness_by_age.csv", index=False)
    print(c.pivot(index="age", columns="year", values="childless_pct").to_string())
    write_html(plot_childless(c), OUT / "germany_childlessness_by_age.html")
    z = census()
    z.round(2).to_csv(OUT / "germany_census_by_age.csv", index=False)
    print(z.pivot_table(index=["measure", "sex", "age"], columns="year", values="pct", sort=False).round(1).to_string())
    write_html(plot_census(z[z.measure == "never_married"], "Germany: never married, by age", 100),
               OUT / "germany_never_married_by_age.html")
    write_html(plot_census(z[z.measure == "living_alone"], "Germany: living alone, by age", 40),
               OUT / "germany_living_alone_by_age.html")


if __name__ == "__main__":
    main()
