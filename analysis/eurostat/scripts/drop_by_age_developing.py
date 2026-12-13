"""Change in TFR by age of mother since 2010 in developing countries where it fell: registered births, and DHS surveys.

Developing: low or middle income in the World Bank's 2010 classification, outside Europe and Turkey (which are in
drop_by_age.py). Same age groups as drop_by_age.py; TFR fell by more than 0.1, or 0.3
for DHS, whose rates are noisier.

Registered: births per woman by 5-year age group, 2010 to the latest year from 2019 on, from analysis/NSO/outputs
(asfr_more.csv, asfr_asia.csv, asfr_arg.csv, asfr_by_order_{bra,mex,col}.csv), analysis/HFC/outputs/mus_asfr_by_order.csv,
analysis/HFC/scripts/uruguay_by_order.py and HFD asfrRR (Chile). TFR is five times the sum over 15-49; India is SRS.
DHS: age-specific rates over the three years before each survey (FE_FRTR_W_A15 to A45, cached in data_dir("DHS")).
First survey is the one nearest 2010 in 2007-2013, last the latest from 2017 on, at least five years later.

Outputs (analysis/eurostat/outputs/): drop_by_age_developing.csv (shares of the fall by age), drop_by_age_developing.html and
drop_by_age_dhs.html (the same as bars), and birth rates by age over time, one panel per country: developing_rates_by_age.html, developing_rates_by_age_dhs.html.
"""

import json
import sys
import urllib.request

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html
from drop_by_age import COLORS, GROUPS, MIN_FALL, OUT, chart as share_chart

sys.path.insert(0, str(REPO / "analysis" / "HFC" / "scripts"))
import uruguay_by_order as ury

NAMES = {"ARG": "Argentina", "ARM": "Armenia", "AZE": "Azerbaijan", "BGD": "Bangladesh", "BRA": "Brazil", "CHL": "Chile",
         "COL": "Colombia", "CUB": "Cuba", "DOM": "Dominican Republic", "DZA": "Algeria", "GEO": "Georgia", "IND": "India",
         "KAZ": "Kazakhstan", "MEX": "Mexico", "MNG": "Mongolia", "MUS": "Mauritius", "MYS": "Malaysia",
         "PHL": "Philippines", "THA": "Thailand", "TUN": "Tunisia", "URY": "Uruguay"}
START, MIN_END = 2010, 2019
THRESHOLD = {"registered": MIN_FALL, "DHS": 0.3}  # survey rates are noisier
EUROPE = {"Albania"}
DOUBTFUL = {"NG2025DHS"}  # TFR 4.2 a year after 4.8 in NG2024DHS
FIRST_YEAR = 2000
SPARSE = {"PHL", "THA"}  # gap years
BANDS = list(range(15, 50, 5))
NSO = outputs_dir("NSO")


def five_year(d):
    """DataFrame(year, age, asfr by single age) -> mean rate by 5-year group."""
    d = d[d.age.between(15, 49)]
    return d.assign(lo=d.age // 5 * 5).groupby(["year", "lo"]).asfr.mean().reset_index()


def registered():
    m = pd.read_csv(NSO / "asfr_more.csv")
    parts = [m[m.order == "total"], pd.read_csv(NSO / "asfr_asia.csv"), pd.read_csv(NSO / "asfr_arg.csv").assign(iso="ARG")]
    g = pd.concat(parts)[["iso", "year", "group", "asfr"]]
    g["lo"] = g.group.str[:2].astype(int)
    u = (ury.births() / ury.women()).dropna().rename_axis("year").reset_index().melt("year", var_name="group", value_name="asfr")
    frames = [g, u.assign(iso="URY", lo=u.group.str[:2].astype(int))]
    for c in ("bra", "mex", "col"):
        d = pd.read_csv(NSO / f"asfr_by_order_{c}.csv")
        frames.append(five_year(d.assign(asfr=d.filter(regex=r"^f\d").sum(axis=1))).assign(iso=c.upper()))
    d = pd.read_csv(outputs_dir("HFC") / "mus_asfr_by_order.csv")
    frames.append(five_year(d.assign(asfr=d.filter(regex=r"^f\d").sum(axis=1))).assign(iso="MUS"))
    h = read_hfd("asfrRR.txt", ["code", "year", "age", "asfr"], na_values=".")
    h = h[h.code == "CHL"].assign(age=lambda x: age_to_int(x["age"]))
    frames.append(five_year(h).assign(iso="CHL"))
    a = pd.concat(frames)
    return a[a.iso.isin(NAMES) & a.lo.isin(BANDS)]


def dhs():
    frames = []
    for lo in BANDS:
        p = data_dir("DHS") / f"FE_FRTR_W_A{lo}.json"
        if not p.exists():
            url = f"https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_FRTR_W_A{lo}&breakdown=national&perpage=1000&f=json"
            with urllib.request.urlopen(url, timeout=180) as r:
                p.write_bytes(r.read())
        j = json.loads(p.read_text(encoding="utf-8"))
        assert j["TotalPages"] == 1, p
        frames.append(pd.DataFrame(j["Data"]).assign(lo=lo))
    d = pd.concat(frames)
    d = d[(d.IsTotal == 1) & d.SurveyType.eq("DHS") & ~d.CountryName.isin(EUROPE) & ~d.SurveyId.isin(DOUBTFUL)]
    d = d.assign(iso=d.CountryName.replace({"Cote d'Ivoire": "Côte d'Ivoire", "Congo Democratic Republic": "DR Congo"}), year=d.SurveyYear.astype(int), asfr=d.Value / 1000)
    assert not d.duplicated(["iso", "year", "lo"]).any()
    return d


def row(iso, name, t, start, end):
    """t: year x lower age of 5-year rates."""
    d = 5 * (t.loc[end] - t.loc[start])
    s = {g: d.loc[lo:hi].sum() for g, lo, hi in GROUPS}
    return dict(iso=iso, country=name, start=start, end=end, tfr_start=5 * t.loc[start].sum(), tfr_end=5 * t.loc[end].sum(),
                change=d.sum(), **s)


def table():
    rows = []
    for c, x in registered().groupby("iso"):
        t = x.pivot(index="year", columns="lo", values="asfr").dropna(subset=BANDS[:-1]).fillna(0)
        end = int(t.index.max())
        assert START in t.index, c
        if end >= MIN_END:
            rows.append(dict(source="registered", **row(c, NAMES[c], t, START, end)))
        else:
            print("ends too early:", c, end)
    for c, x in dhs().groupby("iso"):
        t = x.pivot(index="year", columns="lo", values="asfr").dropna(subset=BANDS[:-1]).fillna(0)
        starts = [y for y in t.index if 2007 <= y <= 2013]
        if not starts:
            continue
        s, e = min(starts, key=lambda y: abs(y - START)), int(t.index.max())
        if e >= 2017 and e - s >= 5:
            rows.append(dict(source="DHS", **row(c, c, t, s, e)))
    return pd.DataFrame(rows)


def chart(x, rates, file, src, cols=4):
    """Births per 1,000 women by age group (mean of the 5-year rates) over time, steepest fall first."""
    rows = -(-len(x) // cols)
    fig = make_subplots(rows, cols, subplot_titles=x.country.tolist(), shared_yaxes=True, shared_xaxes="all",
                        horizontal_spacing=0.025, vertical_spacing=0.3 / rows)
    for k, (iso, name) in enumerate(zip(x.iso, x.country)):
        r = rates[(rates.iso == iso) & (rates.year >= FIRST_YEAR)]
        for g, lo, hi in GROUPS:
            if g == "35+":
                hi, g = 44, "35–44"
            y = 1000 * r[r.lo.between(lo, hi)].groupby("year").asfr.mean()
            if src == "registered":
                y = y.reindex(range(y.index.min(), y.index.max() + 1)) if iso not in SPARSE else y
            fig.add_scatter(x=y.index, y=y, name=g, legendgroup=g, showlegend=k == 0, row=k // cols + 1, col=k % cols + 1,
                            mode="lines+markers" if src == "DHS" or iso in SPARSE else "lines", line=dict(color=COLORS[next(n for n, a, _ in GROUPS if a == lo)], width=2),
                            marker=dict(size=5), hovertemplate=f"{name}, {g}, %{{x}}: %{{y:.0f}}<extra></extra>")
    fig.add_vline(x=START, line=dict(color="#999", width=1, dash="dot"))
    top = max(np.nanmax(t.y) for t in fig.data)
    fig.update_yaxes(range=[0, 1.05 * top])
    fig.update_xaxes(range=[FIRST_YEAR, 2026], dtick=10, showticklabels=True)
    fig.update_yaxes(title_text="Per 1,000 women", col=1, title_font=dict(size=11))
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title="Births per 1,000 women by age of mother", margin=dict(t=110, l=10, r=15, b=40),
                      height=130 + 190 * rows, hovermode="closest",
                      legend=dict(orientation="h", x=0, yref="container", y=1 - 72 / (130 + 190 * rows), yanchor="middle", traceorder="normal", bgcolor="rgba(0,0,0,0)"))
    print(file, fig.layout.height)
    write_html(fig, OUT / file, height=f"{fig.layout.height}px")


def main():
    d = table()
    d.round(4).to_csv(OUT / "drop_by_age_developing.csv", index=False)
    names = [g for g, *_ in GROUPS]
    for src, x in d.groupby("source"):
        f = x[x.change < -THRESHOLD[src]]
        print(f"\n{src}: {len(f)} of {len(x)} fell; not: {sorted(set(x.country) - set(f.country))}")
        sh = 100 * f[names].div(f.change, axis=0)
        sh.insert(0, "country", f.country)
        sh["u25"] = sh["Under 20"] + sh["20–24"]
        sh["m"] = sh["25–29"] + sh["30–34"]
        print(sh.round(0).sort_values("u25").to_string())
        print(sh[names + ["u25", "m"]].median().round(0).to_dict(), "u25>m:", (sh.u25 > sh.m).sum(), sh.country[sh.u25 > sh.m].tolist())
        for _, r in f.sort_values("change").iterrows():
            print(f"| {r.country} | {r.start}–{r.end} | {r.tfr_start:.2f} → {r.tfr_end:.2f} | {r.change:+.2f} | ".replace("-", "−")
                  + " | ".join(f"{100 * r[n] / r.change:.0f}%".replace("-", "−") for n in names) + " |")
        md = 100 * f[names].div(f.change, axis=0).median()
        print(f"| **Median of {len(f)}** | | | | " + " | ".join(f"**{v:.0f}%**".replace("-", "−") for v in md) + " |")
    for src, rates, file in (("registered", registered(), "developing_rates_by_age.html"),
                             ("DHS", dhs(), "developing_rates_by_age_dhs.html")):
        x = d[(d.source == src) & (d.change < -THRESHOLD[src])].sort_values("change")
        chart(x, rates, file, src)
        share_chart(x, "drop_by_age_developing.html" if src == "registered" else "drop_by_age_dhs.html")
        print(src, "share chart height", 180 + 22 * len(x))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
