"""Births by mother's age and whether she has a partner at home, Mexico and Colombia.

Mexico: INEGI Estadistica de Nacimientos Registrados (ENR) microdata, one DBF per registration year. Births of
  year Y are those registered in Y or Y+1, by age at the birth (EDAD_MADN) and status at registration
  (EDOCIV_MAD: 1 single, 2 married, 3 consensual union, 4 divorced, 5 separated, 6 widowed or the like, 9 not stated;
  the three small codes are pooled, so their order doesn't matter).
Colombia: DANE Estadisticas Vitales (EEVV) birth microdata, one release per year or group of years (URLs in
  births_by_order_download.py), EDAD_MADRE in 5-year groups and EST_CIVM (1 and 2 living with a partner for two
  years or more, or less; 3 separated or divorced, 4 widowed, 5 single, 6 married, 9 not stated), from 2008.

    pixi run python analysis/NSO/scripts/births_by_partnership_latam.py

Caches counts in data/NSO/<mex|col>/partnership/<file>.csv. Writes to analysis/NSO/outputs/:
births_by_partnership_latam.csv (country, year, age, status, births), births_no_partner_share_latam.html and
births_by_partnership_latam.html.
"""

import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
from births_by_order_download import COL_AGE_GROUP, COL_FILES, MEX_URL, UA, _col_members  # noqa: E402
from common.dbf import read_dbf, to_int  # noqa: E402
from common.paths import data_dir, outputs_dir  # noqa: E402
from common.plot_colors import age_color  # noqa: E402
from common.plotting import write_html, y_limits_switch  # noqa: E402

OUT = outputs_dir("NSO")
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
MEX_BIRTHS = range(2000, 2025)
COL_KEYS = [k for k in COL_FILES if int(str(k)[:4]) >= 2008]


def band(age):
    """Five-year group; "other" is under 15, 45 and over, or not stated (which grows to over 8% of Mexico's births)."""
    return np.select([(age >= int(a[:2])) & (age <= int(a[3:])) for a in AGES], AGES, default="other")


def table(year, age, code):
    return pd.DataFrame({"year": year, "age": age, "code": code}).value_counts().rename("births").reset_index()


def mexico(reg_year):
    path = data_dir("NSO") / "mex" / "partnership" / f"{reg_year}.csv"
    if path.exists():
        return pd.read_csv(path)
    r = requests.get(MEX_URL.format(y=reg_year), headers=UA, timeout=300)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = next(n for n in z.namelist() if n.lower().startswith("nacim") and n.lower().endswith(".dbf"))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f"{reg_year}.dbf"
    tmp.write_bytes(z.read(name))
    try:
        d = read_dbf(tmp, {"ANO_NAC", "EDAD_MADN", "EDOCIV_MAD"})
        out = table(to_int(d["ANO_NAC"]), band(to_int(d["EDAD_MADN"])), to_int(d["EDOCIV_MAD"]))
        del d
    finally:
        tmp.unlink()
    out = out[out.year >= reg_year - 1]
    out.to_csv(path, index=False)
    print(f"Mexico, registered {reg_year}: {out.births.sum():,}", flush=True)
    return out


def colombia(key):
    path = data_dir("NSO") / "col" / "partnership" / f"{key}.csv"
    if path.exists():
        return pd.read_csv(path)
    catalog, _, ident = COL_FILES[key].split("/")[-3:]
    local = list((data_dir("NSO") / "col").glob(f"{catalog}_{ident}_*.zip"))
    if local:
        raw = local[0].read_bytes()
    else:
        r = requests.get(COL_FILES[key], headers=UA, timeout=600)
        r.raise_for_status()
        raw = r.content
    parts = []
    for name, b in _col_members(zipfile.ZipFile(io.BytesIO(raw))):
        first = b[:5000].decode("latin1").splitlines()[0]
        sep = max([",", ";", "\t", "|"], key=first.count)
        d = pd.read_csv(io.BytesIO(b), sep=sep, encoding="latin1", dtype=str,
                        usecols=lambda c: c.strip().strip('"ï»¿').upper() in {"ANO", "EDAD_MADRE", "EST_CIVM"})
        d.columns = d.columns.str.strip().str.strip('"ï»¿').str.upper()
        d = d.apply(pd.to_numeric, errors="coerce").fillna(-1).astype(int)
        age = band(d.EDAD_MADRE.map(COL_AGE_GROUP).fillna(-1).to_numpy())
        parts.append(table(d.ANO.to_numpy(), age, d.EST_CIVM.to_numpy()))
    out = pd.concat(parts).groupby(["year", "age", "code"], as_index=False).births.sum()
    if isinstance(key, int):
        out = out[out.year == key]
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    print(f"Colombia {key}: {out.births.sum():,}", flush=True)
    return out


STATUS = {"Mexico": {1: "no partner", 4: "no partner", 5: "no partner", 6: "no partner", 2: "married", 3: "cohabiting"},
          "Colombia": {1: "cohabiting", 2: "cohabiting", 3: "no partner", 4: "no partner", 5: "no partner", 6: "married"}}


def build():
    with ProcessPoolExecutor(4) as ex:
        col = ex.map(colombia, COL_KEYS)
        mex = list(ex.map(mexico, range(MEX_BIRTHS[0], MEX_BIRTHS[-1] + 2)))
        col = list(col)
    m = pd.concat(mex)
    m = m[m.year.isin(MEX_BIRTHS)].assign(country="Mexico")
    d = pd.concat([m, pd.concat(col).assign(country="Colombia")])
    d["status"] = [STATUS[c].get(k, "not stated") for c, k in zip(d.country, d.code)]
    return d, d.groupby(["country", "year", "age", "status"], as_index=False).births.sum()


COUNTRIES = ["Mexico", "Colombia"]
STATUS_STYLE = {"no partner": ("No partner at home", "#c0392b"), "cohabiting": ("Cohabiting", "#2a7fb8"),
                "married": ("Married", "#555555")}


def shares(d):
    """% of births at each age with a stated status that were to mothers with no partner at home."""
    w = d[(d.status != "not stated") & (d.age != "other")].pivot_table(index=["country", "year", "age"], columns="status", values="births",
                                                aggfunc="sum")
    return (100 * w["no partner"] / w.sum(axis=1)).rename("share").reset_index()


def style(fig, title, legend):
    fig.update_xaxes(showgrid=False, ticks="outside", range=[1999.5, 2024.8], dtick=5, tick0=2000)
    fig.update_yaxes(gridcolor="#e5e5e5", zeroline=False, rangemode="tozero")
    fig.update_layout(title=dict(text=title, x=0, xref="paper", y=0.97, yref="container", yanchor="top", font_size=16),
                      template="plotly_white", height=540,
                      margin=dict(l=60, r=15, t=130, b=70),
                      legend=dict(title=legend, orientation="h", x=0.5, xanchor="center", y=-0.1, yanchor="top"))


def share_chart(s):
    fig = make_subplots(cols=2, rows=1, subplot_titles=COUNTRIES, horizontal_spacing=0.07)
    for j, c in enumerate(COUNTRIES):
        for a in AGES:
            x = s[(s.country == c) & (s.age == a)].sort_values("year")
            fig.add_trace(go.Scatter(x=x.year, y=x.share, mode="lines", name=a, legendgroup=a, showlegend=j == 0,
                                     line=dict(color=age_color(a), width=2.2),
                                     hovertemplate=f"{c}, {a}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=1, col=j + 1)
    fig.update_yaxes(title_text="% of births", row=1, col=1)
    style(fig, "Births to mothers with no partner at home, % of births at each age", "Mother's age")
    y_limits_switch(fig, y=1.08)
    write_html(fig, OUT / "births_no_partner_share_latam.html", height="540px")


def births_chart(d):
    fig = make_subplots(cols=2, rows=1, subplot_titles=COUNTRIES, horizontal_spacing=0.07)
    n = d.groupby(["country", "year", "status"], as_index=False).births.sum()
    for j, c in enumerate(COUNTRIES):
        for s, (label, color) in STATUS_STYLE.items():
            x = n[(n.country == c) & (n.status == s)].sort_values("year")
            fig.add_trace(go.Scatter(x=x.year, y=x.births / 1000, mode="lines", name=label, legendgroup=s,
                                     showlegend=j == 0, line=dict(color=color, width=2.2),
                                     hovertemplate=f"{c}, {label.lower()}, %{{x}}: %{{y:.0f}} thousand<extra></extra>"),
                          row=1, col=j + 1)
    fig.update_yaxes(title_text="Births, thousands", row=1, col=1)
    style(fig, "Births by whether the mother has a partner at home", "Mother")
    y_limits_switch(fig, shared=False, y=1.08)
    write_html(fig, OUT / "births_by_partnership_latam.html", height="540px")


def main():
    _, d = build()
    d.to_csv(OUT / "births_by_partnership_latam.csv", index=False)
    s = shares(d)
    share_chart(s)
    births_chart(d)
    show = s[s.year.isin([2000, 2008, 2010, 2015, 2019, 2024])]
    print(show.pivot_table(index=["country", "age"], columns="year", values="share").round(1).to_string())
    n = d.pivot_table(index=["country", "year"], columns="status", values="births", aggfunc="sum")
    print((n / 1000).round(0).loc[lambda x: x.index.get_level_values(1).isin([2000, 2008, 2010, 2015, 2019, 2024])])
    print("Not stated, %:", (100 * n["not stated"] / n.sum(axis=1)).round(1).unstack().to_string())
    a = d[d.year.isin([2010, 2024])].pivot_table(index=["country", "age"], columns=["status", "year"], values="births")
    print("Change 2010-2024, %:", (100 * (a.xs(2024, axis=1, level=1) / a.xs(2010, axis=1, level=1) - 1)).round(0).to_string())


if __name__ == "__main__":
    main()
