"""Change in 15-year-olds' sexual experience (HBSC 2014-2022) against change in births at ages 15-19.

Teen births: Eurostat demo_frate (Y15-19; Belgium's regions from demo_r_frate2, mean of ages 15-19),
Nomis NM_207_1 under-20 rates for England and Wales, HFD for Scotland and Canada, HFC official rates for
Armenia and Israel (Israel 2021, its last year, for 2022). Moldova is left out: its rates change population
base between the two years.

Inputs (not tracked in git):
  data_dir("eurostat")/demo_frate.csv (see analysis/eurostat/scripts/young_fertility.py)
  data_dir("eurostat")/demo_r_frate2_be_uk.csv
    https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_r_frate2/A.NR..BE2+BE3+BE1+UKL+UKM+FI/?format=SDMX-CSV&startPeriod=2012
  data_dir("SURVEYS")/hbsc/nomis_birth_rates_under18_under20_E_W.csv
    https://www.nomisweb.co.uk/api/v01/dataset/NM_207_1.data.csv?geography=2092957699,2092957700&measure=5,12&measures=20100&time=2013-2025&select=date,geography_name,measure_name,obs_value
  data_dir("HFD")/HFD.zip, data_dir("NSO")/more/hfc_{ARM,ISR}_ASFRstand_TOT.txt (see analysis/NSO/scripts/more_births_by_age.py)
Run from the repo root: pixi run python analysis/SURVEYS/scripts/hbsc_vs_teen_births.py
"""

import sys
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("SURVEYS")
CSV = REPO / "research" / "data" / "hbsc_vs_teen_births.csv"
EUROSTAT = {
    "Albania": "AL", "Austria": "AT", "Bulgaria": "BG", "Croatia": "HR", "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE",
    "Finland": "FI", "France": "FR", "Germany": "DE", "Greece": "EL", "Hungary": "HU", "Iceland": "IS", "Ireland": "IE",
    "Italy": "IT", "Latvia": "LV", "Lithuania": "LT", "Luxembourg": "LU", "Malta": "MT", "Netherlands": "NL",
    "North Macedonia": "MK", "Poland": "PL", "Portugal": "PT", "Romania": "RO", "Slovakia": "SK", "Slovenia": "SI",
    "Spain": "ES", "Sweden": "SE", "Switzerland": "CH",
}


def teen_births():
    """{(country, year): births per 1,000 women aged 15-19}"""
    out = {}
    d = pd.read_csv(data_dir("eurostat") / "demo_frate.csv", usecols=["age", "geo", "TIME_PERIOD", "OBS_VALUE"])
    d = d[d.age == "Y15-19"].set_index(["geo", "TIME_PERIOD"]).OBS_VALUE
    for c, g in EUROSTAT.items():
        out |= {(c, y): 1000 * v for y, v in d[g].dropna().items()}
    r = pd.read_csv(data_dir("eurostat") / "demo_r_frate2_be_uk.csv")
    r = r[r.age.isin([f"Y{a}" for a in range(15, 20)])].groupby(["geo", "TIME_PERIOD"]).OBS_VALUE.mean()
    for c, g in (("Belgium (Flemish)", "BE2"), ("Belgium (French)", "BE3")):
        out |= {(c, y): 1000 * v for y, v in r[g].items()}
    n = pd.read_csv(data_dir("SURVEYS") / "hbsc" / "nomis_birth_rates_under18_under20_E_W.csv")
    n = n[n.MEASURE_NAME.str.endswith("under 20")]
    out |= {(x.GEOGRAPHY_NAME, int(x.DATE)): x.OBS_VALUE for x in n.itertuples()}
    h = pd.read_csv(zipfile.ZipFile(data_dir("HFD") / "HFD.zip").open("asfrRR.txt"), sep=r"\s+", skiprows=2)
    h = h[h.Age.isin([str(a) for a in range(15, 20)])].assign(v=lambda z: pd.to_numeric(z.ASFR, errors="coerce"))
    h = h.groupby(["Code", "Year"]).v.mean()
    for c, g in (("Scotland", "GBR_SCO"), ("Canada", "CAN")):
        out |= {(c, y): 1000 * v for y, v in h[g].items()}
    for c, g in (("Armenia", "ARM"), ("Israel", "ISR")):
        f = pd.read_csv(data_dir("NSO") / "more" / f"hfc_{g}_ASFRstand_TOT.txt")
        f.columns = f.columns.str.strip()
        f = f[f.Age.between(15, 19) & (f.Collection.str.strip() == "STAT")].assign(v=lambda z: pd.to_numeric(z.ASFR, errors="coerce"))
        f = f.groupby("Year1").v.mean()
        out |= {(c, int(y)): 1000 * v for y, v in f.items()}
    out["Israel", 2022] = out["Israel", 2021]
    return out


def table(lag=0):
    h = pd.read_csv(REPO / "research" / "data" / "survey_hbsc_ever_had_sex.csv")
    h = h[h.year.isin([2014, 2022]) & ~h.country.str.contains("average")]
    w = h.pivot_table(index="country", columns=["sex", "year"], values="value").dropna()
    t = teen_births()
    rows = []
    for c, r in w.iterrows():
        b0, b1 = t.get((c, 2014 + lag)), t.get((c, 2022 + lag))
        if b0 is None or b1 is None or np.isnan(b0) or np.isnan(b1):
            continue
        rows.append(dict(country=c, girls_2014=r["female", 2014], girls_2022=r["female", 2022], boys_2014=r["male", 2014],
                         boys_2022=r["male", 2022], births_2014=b0, births_2022=b1))
    d = pd.DataFrame(rows).set_index("country")
    d["d_girls"], d["d_boys"] = d.girls_2022 - d.girls_2014, d.boys_2022 - d.boys_2014
    d["d_births_pct"] = 100 * (d.births_2022 / d.births_2014 - 1)
    d["d_births"] = d.births_2022 - d.births_2014
    return d


def corr(x, y, n=20000):
    """Pearson r with a percentile bootstrap interval over countries."""
    rng = np.random.default_rng(0)
    x, y = np.asarray(x, float), np.asarray(y, float)
    i = rng.integers(0, len(x), (n, len(x)))
    a, b = x[i] - x[i].mean(1, keepdims=True), y[i] - y[i].mean(1, keepdims=True)
    r = (a * b).sum(1) / np.sqrt((a ** 2).sum(1) * (b ** 2).sum(1))
    return np.corrcoef(x, y)[0, 1], *np.nanpercentile(r, [2.5, 97.5])


NAMED = ["Finland", "Poland", "Czechia", "Bulgaria", "Iceland", "Slovakia", "Wales", "England", "Scotland", "Sweden", "Denmark",
         "Hungary", "Romania", "Malta", "Spain", "Switzerland", "Albania", "Israel", "Canada", "North Macedonia", "Estonia", "Ireland"]


def plot(d, col, title, xtitle, out):
    fig = go.Figure(go.Scatter(
        x=d[col], y=d.d_births_pct, mode="markers+text", text=[c if c in NAMED else "" for c in d.index], textposition="top center",
        textfont=dict(size=10, color="#555"), marker=dict(size=9, color="#1f77b4", line=dict(width=1, color="white")),
        customdata=np.stack([d.index, d[col.replace("d_", "") + "_2014"], d[col.replace("d_", "") + "_2022"], d.births_2014, d.births_2022], axis=1),
        hovertemplate="%{customdata[0]}<br>had sex: %{customdata[1]:.0f}% → %{customdata[2]:.0f}%<br>"
                      "births per 1,000: %{customdata[3]:.1f} → %{customdata[4]:.1f} (%{y:.0f}%)<extra></extra>"))
    fig.add_vline(x=0, line=dict(color="#bbb", width=1))
    fig.add_hline(y=0, line=dict(color="#bbb", width=1))
    fig.update_xaxes(title_text=xtitle)
    fig.update_yaxes(title_text="Change in births per woman aged 15–19", ticksuffix="%")
    fig.update_layout(template="plotly_white", title=title, margin=dict(t=70), showlegend=False, hovermode="closest")
    write_html(fig, OUT / out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = table()
    d.round(2).to_csv(CSV, lineterminator="\n", encoding="utf-8")
    print(len(d), d.round(1).sort_values("d_girls").to_string())
    print("means", d.mean().round(2).to_dict())
    print("aggregate %% change: girls %.1f births %.1f (of unweighted means); median %% change births %.1f" % (
        100 * (d.girls_2022.mean() / d.girls_2014.mean() - 1), 100 * (d.births_2022.mean() / d.births_2014.mean() - 1), d.d_births_pct.median()))
    for who in ("girls", "boys"):
        for lag in (0, 2):
            x = table(lag)
            for y in ("d_births_pct", "d_births"):
                print(who, "lag", lag, y, "n", len(x), "r %.2f (%.2f to %.2f)" % corr(x["d_" + who], x[y]),
                      "Spearman %.2f" % x["d_" + who].rank().corr(x[y].rank()),
                      "slope %.2f" % np.polyfit(x["d_" + who], x[y], 1)[0])
        rel = 100 * (d[who + "_2022"] / d[who + "_2014"] - 1)
        k = d[who + "_2014"] >= 10
        print(who, "% v % (2014 share 10%+)", int(k.sum()), "r %.2f (%.2f to %.2f)" % corr(rel[k], d.d_births_pct[k]), "slope %.2f" % np.polyfit(rel[k], d.d_births_pct[k], 1)[0])
    x = d.d_girls
    print("leave one out r", round(min(np.corrcoef(x.drop(c), d.d_births_pct.drop(c))[0, 1] for c in d.index), 2),
          round(max(np.corrcoef(x.drop(c), d.d_births_pct.drop(c))[0, 1] for c in d.index), 2))
    print("girls' sex rose or flat:", int((x >= 0).sum()), "of which births fell:", int(((x >= 0) & (d.d_births < 0)).sum()),
          "mean births change", round(d.d_births_pct[x >= 0].mean(), 1), "v girls' sex fell:", round(d.d_births_pct[x < 0].mean(), 1), "n", int((x < 0).sum()))
    print("sd of change", round(x.std(), 1), "rounding sd", round(np.sqrt(2 / 12), 2))
    title = "Had sex by 15 (HBSC) and teen births, change 2014–2022"
    plot(d, "d_girls", title, "Change in share of 15-year-old girls who have had sex, percentage points", "hbsc_vs_teen_births_girls.html")
    plot(d, "d_boys", title, "Change in share of 15-year-old boys who have had sex, percentage points", "hbsc_vs_teen_births_boys.html")
