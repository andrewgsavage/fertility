"""US: share of 25-39s living with a spouse or partner by education, sex and five-year age, ACS 1-year PUMS
2008 to 2024, with the change since 2010 split into education mix and within-group change.

Couple as in coupling_by_employment_us.py: the householder's spouse or unmarried partner, or a householder living
with one. Couples living in someone else's home are missed. Group quarters excluded.
Education (SCHL): high school or less; some college or associate degree; bachelor's or more.

Input: data_dir("ACS")/acs_pus_YYYY.zip. Outputs: NSO/outputs/coupling_by_education_us.csv, _mix.csv, _gaps.csv, .html
"""

import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.assortative import BLUE, GREY, ORANGE
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("NSO")
YEARS = [2008, 2010, 2012, 2015, 2017, 2019, 2022, 2024]
EDU = {"High school or less": ORANGE, "Some college": GREY, "Degree": BLUE}
SEXES, BANDS = {2: "Women", 1: "Men"}, ["25–29", "30–34", "35–39"]


def read_year(year):
    rel = "RELSHIPP" if year >= 2019 else "RELP" if year >= 2010 else "REL"
    parts = []
    with zipfile.ZipFile(data_dir("ACS") / f"acs_pus_{year}.zip") as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                parts.append(pd.read_csv(f, usecols=["SERIALNO", "PWGTP", "AGEP", "SEX", rel, "SCHL"],
                                         dtype={"SERIALNO": str}))
    p = pd.concat(parts, ignore_index=True).rename(columns={rel: "REL"})
    head, partner, gq = (20, {21, 22, 23, 24}, {37, 38}) if year >= 2019 else (0, {1, 13}, {16, 17})
    p = p[~p.REL.isin(gq)]
    has_partner = p.REL.isin(partner).groupby(p.SERIALNO).transform("any")
    p["couple"] = p.REL.isin(partner) | ((p.REL == head) & has_partner)
    p = p[p.AGEP.between(25, 39)].copy()
    college, degree = 18, 21  # the 2008 file already has the 2008-on codes
    p["edu"] = np.select([p.SCHL >= degree, p.SCHL >= college], ["Degree", "Some college"], "High school or less")
    p["band"] = np.array(BANDS)[(p.AGEP - 25) // 5]
    p["sex"], p["year"] = p.SEX.map(SEXES), year
    p["wc"] = p.PWGTP * p.couple
    g = p.groupby(["year", "sex", "band", "edu"]).agg(persons=("PWGTP", "sum"), couples=("wc", "sum"), n=("PWGTP", "size"))
    return g.reset_index()


def mix(g, y0, y1):
    rows = []
    for (s, b), x in g.groupby(["sex", "band"]):
        a, c = (x[x.year == y].set_index("edu") for y in (y0, y1))
        rows.append(dict(sex=s, band=b, change=(c.share * c.rate).sum() / 100 - (a.share * a.rate).sum() / 100,
                         mix=((c.share - a.share) * (a.rate + c.rate) / 2).sum() / 100,
                         within=((c.share + a.share) / 2 * (c.rate - a.rate)).sum() / 100))
    return pd.DataFrame(rows).round(2)


def gaps(g, deff=1.8):
    """Degree minus high school or less, and its standard error (simple random sampling times deff)."""
    rows = []
    for (s, b, y), x in g.groupby(["sex", "band", "year"]):
        r = x.set_index("edu")
        p = r.rate / 100
        v = deff * p * (1 - p) / r.n
        gap = r.rate["Degree"] - r.rate["High school or less"]
        rows.append(dict(sex=s, band=b, year=y, gap=gap, se=100 * np.sqrt(v["Degree"] + v["High school or less"])))
    return pd.DataFrame(rows)


def plot(g):
    fig = make_subplots(rows=2, cols=3, shared_xaxes="all", shared_yaxes="all", horizontal_spacing=0.03, vertical_spacing=0.12,
                        subplot_titles=[f"{s}, {b}" for s in SEXES.values() for b in BANDS])
    for i, s in enumerate(SEXES.values()):
        for j, b in enumerate(BANDS):
            for e, color in EDU.items():
                x = g[(g.sex == s) & (g.band == b) & (g.edu == e)]
                fig.add_trace(go.Scatter(x=x.year, y=x.rate, name=e, legendgroup=e, showlegend=i == j == 0, mode="lines+markers",
                                         line=dict(color=color, width=2), marker=dict(size=8), customdata=x[["share"]],
                                         hovertemplate=f"{s} {b}, {e.lower()}, %{{x}}: %{{y:.1f}}%<br>%{{customdata[0]:.0f}}% "
                                                       "of the age group<extra></extra>"), row=i + 1, col=j + 1)
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(tickvals=[2010, 2015, 2020], showticklabels=True)
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title=dict(text="US: living with a spouse or partner, by education", x=0.01),
                      hovermode="closest", margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.08, x=0))
    return fig


if __name__ == "__main__":
    g = pd.concat([read_year(y) for y in YEARS], ignore_index=True)
    g["rate"] = 100 * g.couples / g.persons
    g["share"] = 100 * g.persons / g.groupby(["year", "sex", "band"]).persons.transform("sum")
    g.round(2).to_csv(OUT / "coupling_by_education_us.csv", index=False)
    gaps(g).round(2).to_csv(OUT / "coupling_by_education_us_gaps.csv", index=False)
    m = mix(g, 2010, 2024)
    m.to_csv(OUT / "coupling_by_education_us_mix.csv", index=False)
    print(g.pivot_table(index=["sex", "band", "edu"], columns="year", values="rate").round(1).to_string())
    print(g[g.year.isin([2010, 2024])].pivot_table(index=["sex", "band", "edu"], columns="year", values="share").round(1).to_string())
    print(m.to_string())
    write_html(plot(g), OUT / "coupling_by_education_us.html")
