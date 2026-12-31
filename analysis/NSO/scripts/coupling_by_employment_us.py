"""US: share of people aged 20-39, by 5-year age band, living with a spouse or partner, by employment status and
earnings, with a shift-share of the change, from American Community Survey (ACS) 1-year
Public Use Microdata Sample (PUMS) person files, 2008-2024 (no standard 1-year file for 2020).

Couple: the person is married with the spouse living in the household (MSP), or is the
householder's spouse or unmarried partner, or is the householder and the household contains one.
MSP covers married couples living in someone else's home, e.g. with parents. ACS records other
relationships only to the householder, so cohabiting couples in someone else's home are missed.
Same-sex couples included. Group-quarters residents (prisons, barracks, dorms, care homes) are excluded.

Employment status (ESR; WKHP usual weekly hours, SCH school enrolment):
  Employed full-time   at work or with a job (incl. armed forces), usual hours >= 35
  Employed part-time   usual hours < 35
  Unemployed           looking for and available for work
  Not in labour force, in education   enrolled in school or college in the last 3 months
  Not in labour force, not in education
Earnings: PERNP (wages plus self-employment income over the previous 12 months), ranked into
quintiles within each year, sex and age band. People with equal earnings are put in random order, so
where those with none are more than a fifth of the group they are split at random between quintiles.

Shift-share (symmetric, exact): dC = sum_g ds_g * mean(r_g) [employment mix]
                                     + sum_g mean(s_g) * dr_g [within groups].

Inputs: data/ACS/acs_pus_<year>.zip (not tracked in git; ~600 MB each), from
  https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_pus.zip
Years can be given as arguments; their rows replace the same years in the cells file.
(The Census Data API's PUMS endpoint now needs a key, so the bulk CSV files are used.)

Outputs (analysis/NSO/outputs/):
  coupling_by_employment_us_cells.csv   weighted persons and couple share per year x sex x
                                        age band x employment group x earnings quintile
  coupling_by_employment_us.csv         couple share and population share by employment group
  coupling_by_employment_us_shift_share.csv   change from 2010 to 2019 and to 2024 split into mix vs within
  coupling_by_employment_us.html        couple share by employment group, 2008-2024
  employment_groups_share_us.html       share of the population in each employment group, 2008-2024
  coupling_by_earnings_us.html          couple share by earnings quintile, 2008-2024
"""

import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import income_colors
from common.plotting import write_html

DATA = data_dir("ACS")
OUT = outputs_dir("NSO")
YEARS = [y for y in range(2008, 2025) if y != 2020]
BASE_YEAR = 2010
BANDS = [f"{a}-{a + 4}" for a in range(20, 40, 5)]
SEXES = {1: "Men", 2: "Women"}
GROUPS = ["Employed full-time", "Employed part-time", "Unemployed",
          "Not in labour force, in education", "Not in labour force, not in education"]
COLORS = dict(zip(GROUPS, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"]))


def read_year(year):
    """People aged 20-39 with their couple status. Reads in pieces: a whole file needs over 1 GB of memory."""
    rel = "RELSHIPP" if year >= 2019 else "RELP" if year >= 2010 else "REL"  # same codes in REL and RELP
    if year >= 2019:
        head, partner, gq = 20, {21, 22, 23, 24}, {37, 38}
    else:
        head, partner, gq = 0, {1, 13}, {16, 17}
    cols = ["SERIALNO", "PWGTP", "AGEP", "SEX", rel, "ESR", "WKHP", "SCH", "PERNP", "MSP"]
    parts, with_partner = [], set()
    with zipfile.ZipFile(DATA / f"acs_pus_{year}.zip") as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                for p in pd.read_csv(f, usecols=cols, dtype={c: str if c == "SERIALNO" else "float64" for c in cols},
                                     na_values=" ", chunksize=200_000):  # 2014 pads blanks with a space
                    p = p.rename(columns={rel: "REL"})
                    with_partner.update(p.SERIALNO[p.REL.isin(partner)])
                    parts.append(p[p.AGEP.between(20, 39) & ~p.REL.isin(gq)])
    p = pd.concat(parts, ignore_index=True)
    p["couple"] = p.REL.isin(partner) | ((p.REL == head) & p.SERIALNO.isin(with_partner)) | (p.MSP == 1)
    return p


def classify(p):
    p = p.sample(frac=1, random_state=0)
    lo = p.AGEP.astype(int) // 5 * 5
    p["band"] = lo.astype(str) + "-" + (lo + 4).astype(str)
    emp = p.ESR.isin([1, 2, 4, 5])
    enrolled = p.SCH.isin([2, 3])
    p["group"] = np.select(
        [emp & (p.WKHP >= 35), emp, p.ESR == 3, enrolled],
        GROUPS[:4], default=GROUPS[4])
    p["earn_q"] = 0
    for _, idx in p.groupby(["SEX", "band"]).groups.items():
        x = p.loc[idx].sort_values("PERNP", kind="mergesort")
        cum = x.PWGTP.cumsum() / x.PWGTP.sum()
        p.loc[x.index, "earn_q"] = np.minimum(5, np.floor(cum.values * 5 - 1e-9).astype(int) + 1)
    return p


def year_cells(y):
    p = classify(read_year(y))
    p["w_cpl"] = p.PWGTP * p.couple
    c = p.groupby(["SEX", "band", "group", "earn_q"]).agg(
        persons=("PWGTP", "sum"), couples=("w_cpl", "sum"), n=("PWGTP", "size")).reset_index()
    c.insert(0, "year", y)
    print(y, f"{len(p):,} persons aged 20-39", flush=True)
    return c


def cells(years, old=None):
    """Count these years; rows for other years are kept from old."""
    with ProcessPoolExecutor(4) as ex:
        c = pd.concat(ex.map(year_cells, years))
    c["sex"] = c.SEX.map(SEXES)
    c = c.drop(columns="SEX")
    return c if old is None else pd.concat([old[~old.year.isin(years)], c]).sort_values("year", kind="mergesort")


def by_group(c, col):
    g = c.groupby(["year", "sex", "band", col])[["persons", "couples", "n"]].sum().reset_index()
    tot = g.groupby(["year", "sex", "band"]).persons.transform("sum")
    g["share"] = 100 * g.persons / tot
    g["couple_rate"] = 100 * g.couples / g.persons
    return g


def shift_share(g, y0=BASE_YEAR, y1=YEARS[-1]):
    rows = []
    for (sex, band), x in g.groupby(["sex", "band"]):
        a = x[x.year == y0].set_index("group")
        b = x[x.year == y1].set_index("group")
        ds, dr = b.share - a.share, b.couple_rate - a.couple_rate
        comp = (ds / 100 * (a.couple_rate + b.couple_rate) / 2).sum()
        within = ((a.share + b.share) / 200 * dr).sum()
        c0 = (a.share * a.couple_rate).sum() / 100
        c1 = (b.share * b.couple_rate).sum() / 100
        rows.append(dict(sex=sex, band=band, year0=y0, year1=y1, couple_0=c0, couple_1=c1,
                         change=c1 - c0, composition=comp, within=within,
                         **{f"within: {k}": v for k, v in ((a.share + b.share) / 200 * dr).items()}))
    return pd.DataFrame(rows).round(2)


def plot(g, col, order, colors, title, ytitle, y="couple_rate"):
    """Lines by group of y: couple_rate, or share, the group's percent of everyone of that sex and age."""
    fig = make_subplots(rows=2, cols=len(BANDS), shared_yaxes=True, vertical_spacing=0.12, horizontal_spacing=0.03,
                        subplot_titles=[f"{s} {b.replace('-', '–')}" for s in SEXES.values() for b in BANDS])
    for i, sex in enumerate(SEXES.values()):
        for j, band in enumerate(BANDS):
            for k in order:
                x = g[(g.sex == sex) & (g.band == band) & (g[col] == k)].set_index("year")
                x = x.reindex(range(YEARS[0], YEARS[-1] + 1)).reset_index()  # breaks the line at 2020
                name = k if isinstance(k, str) else f"Quintile {k}"
                fig.add_trace(go.Scatter(
                    x=x.year, y=x[y], mode="lines+markers", name=name, legendgroup=name,
                    showlegend=(i == 0 and j == 0), line=dict(color=colors[k], width=2),
                    customdata=x[["couple_rate", "share"]],
                    hovertemplate=f"{sex} {band}, {name.lower()} %{{x}}: %{{customdata[0]:.1f}}% in a couple"
                                  " (%{customdata[1]:.1f}% of age group)<extra></extra>",
                ), row=i + 1, col=j + 1)
    fig.update_yaxes(ticksuffix="%", range=[0, 90])
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_xaxes(dtick=5, tick0=2010)
    fig.update_layout(template="plotly_white", title=title, height=720,
                      legend=dict(orientation="h", y=-0.1), margin=dict(t=90), hovermode="closest")
    return fig


if __name__ == "__main__":
    path = OUT / "coupling_by_employment_us_cells.csv"
    some = [int(a) for a in sys.argv[1:]]
    c = cells(some, pd.read_csv(path)) if some else cells(YEARS)
    c.to_csv(path, index=False)
    g = by_group(c, "group")
    # 2019 as well as the latest year: the rise after 2019 is not seen in the CPS
    ss = pd.concat([shift_share(g, y1=y) for y in (2019, YEARS[-1])])
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    tab = g.pivot_table(index=["sex", "band", "group"], columns="year", values=["share", "couple_rate"]).round(1)
    print(tab.to_string())
    print(ss.to_string())
    tot = g.groupby(["year", "sex", "band"]).apply(lambda x: 100 * x.couples.sum() / x.persons.sum(),
                                                   include_groups=False)
    print(tot.round(1).unstack("year").to_string())
    q = by_group(c, "earn_q")
    print(q.pivot_table(index=["sex", "band", "earn_q"], columns="year", values="couple_rate").round(1).to_string())
    g.round(2).to_csv(OUT / "coupling_by_employment_us.csv", index=False)
    ss.to_csv(OUT / "coupling_by_employment_us_shift_share.csv", index=False)
    write_html(plot(g, "group", GROUPS, COLORS, "US: living with a spouse or partner, by employment status",
                    "% in a couple"), OUT / "coupling_by_employment_us.html")
    write_html(plot(g, "group", GROUPS, COLORS, "US: share of all people in each employment group", "% of age group", "share"),
               OUT / "employment_groups_share_us.html")
    write_html(plot(q, "earn_q", list(range(1, 6)), income_colors(range(1, 6)),
                    "US: living with a spouse or partner, by earnings quintile (1 = lowest)",
                    "% in a couple"), OUT / "coupling_by_earnings_us.html")
