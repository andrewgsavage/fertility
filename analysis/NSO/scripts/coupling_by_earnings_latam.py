"""Mexico, Peru, Argentina: share of people aged 20-39, by 5-year age band, living with a partner, by own earnings and by
employment, with a shift-share of the change, from open household-survey microdata.

Partner, age, sex and weight come from living_arrangements/latam_other.py, so the totals match
living_arrangements_latam_other.csv. Employment and earnings come from:
  Mexico     INEGI ENIGH 2008-2024, every two years: poblacion (worked last month, looked for work, attends school),
             trabajos (weekly hours, all jobs) and ingresos (ing_tri, quarterly average of the last six months) for the
             income codes in MEX_WORK, which add up to INEGI's household ingtrab less pay in kind in 94-97% of households
  Peru       INEI ENAHO module 500, 2008-2025: ocu500, usual or last week's hours, p546 (studied last week, asked only of
             people without work) and annualised cash earnings with INEI's imputations (i524a1, i530a, i538a1, i541a)
  Argentina  INDEC EPH, same quarters as latam_other.py: ESTADO, hours last week, CH10 and last month's earnings (P21 main
             job, TOT_P12 others). To 2014 INDEC filled in missing earnings. From 2016 they are -9, and its weight
             PONDIIO makes up for them; it is used for everything by earnings.

Employment groups as in coupling_by_employment_us.py: full-time is 35 hours or more over all jobs. Workers with no hours
(off work that week, or not recorded) are counted as full-time. Earnings groups as in hbai_coupling_by_earnings.py:
no earnings, then weighted thirds of earners within sex, age band and year, with equal amounts kept together.

    pixi run python analysis/NSO/scripts/coupling_by_earnings_latam.py

Outputs (analysis/NSO/outputs/):
  coupling_by_earnings_latam.csv               by year: share of people and share with a partner in each group
  coupling_by_earnings_latam_change.csv        first and last periods, with 95% intervals
  coupling_by_earnings_latam_shift_share.csv   change split into employment mix and within groups
  coupling_by_earnings_latam.html, earnings_groups_share_latam.html,
  coupling_by_employment_latam.html, employment_groups_share_latam.html
"""

import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import NO_INCOME_LINE, income_colors
from common.plotting import write_html
from common.smooth import noise_ratio, trend_traces

sys.path.insert(0, str(Path(__file__).parent / "living_arrangements"))
import latam_other as lat  # noqa: E402

OUT = outputs_dir("NSO")
BANDS = [f"{a}-{a + 4}" for a in range(20, 40, 5)]
SEXES = {1: "Men", 2: "Women"}
EMPLOYMENT = ["Employed full-time", "Employed part-time", "Unemployed",
              "Not in labour force, in education", "Not in labour force, not in education"]
EARNINGS = ["No earnings", "Lowest third", "Middle third", "Highest third"]
COLORS = {**dict(zip(EMPLOYMENT, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"])),
          **income_colors(EARNINGS[1:]), "No earnings": NO_INCOME_LINE["color"]}
YEARS = {"Mexico": list(range(2008, 2025, 2)), "Peru": list(range(2008, 2026)),
         "Argentina": [y for y in range(2003, 2026) if y not in (2007, 2015)]}
PERIODS = {"Mexico": ([2010], [2024]), "Peru": ([2009, 2010, 2011], [2023, 2024, 2025]),
           "Argentina": ([2009, 2010, 2011], [2023, 2024, 2025])}
BREAKS = {"Argentina": (2016,), "Mexico": (2016,), "Peru": ()}  # relaunched survey; new series
MIN_N = 50  # people in a group in a year
MEX_WORK = {f"P{k:03d}" for a, b in ((1, 9), (11, 16), (18, 22), (68, 81)) for k in range(a, b + 1)}
num = lat.num


# ---------------------------------------------------------------- employment and earnings by person
def work_mex(y):
    def table(path, use):
        z = zipfile.ZipFile(path)
        clean = lambda c: re.sub(r"\W", "", c.lower()).replace("ï", "")
        t = pd.read_csv(z.open(next(m for m in z.namelist() if m.lower().endswith(".csv"))), dtype=str,
                        encoding="latin-1", usecols=lambda c: clean(c) in use)
        t.columns = [clean(c) for c in t]
        t["pid"] = (t.folioviv.str.strip().str.lstrip("0") + "-" + t.foliohog.str.strip() + "-"
                    + num(t.numren).astype(int).astype(str))
        return t

    ids = {"folioviv", "foliohog", "numren"}
    old = y <= 2014
    extra = {}
    for kind in ("trabajos", "ingresos"):
        name = f"ncv_{kind}_{y}_concil_2010_csv.zip" if old else f"enigh{y}_ns_{kind}_csv.zip"
        extra[kind] = lat.get(f"{lat.ENIGH}{y}/microdatos/{name}", lat.ROOT / "mex_earn" / f"{kind}_{y}.zip")
    p = table(lat.ROOT / "mex" / (f"ncv_poblacion_{y}.zip" if old else f"enigh{y}_ns_poblacion_csv.zip"),
              ids | {"trabajo", "trabajo_mp", "bustrab_1", "act_pnea1", "act_pnea2", "asis_esc"}).set_index("pid")
    jobs = table(extra["trabajos"], ids | {"htrab"})
    inc = table(extra["ingresos"], ids | {"clave", "ing_tri"})
    inc = inc[inc.clave.str.strip().isin(MEX_WORK)]
    looked = [c for c in ("bustrab_1", "act_pnea1", "act_pnea2") if c in p]
    d = pd.DataFrame(index=p.index)
    if looked:  # the 2012 file has no answer on looking for work
        d["unemployed"] = pd.concat([num(p[c]).eq(1) for c in looked], axis=1).any(axis=1)
    worked = num(p["trabajo_mp" if "trabajo_mp" in p else "trabajo"])
    d["employed"] = worked.eq(1) | p.index.isin(jobs.pid)
    d["student"] = num(p.asis_esc).eq(1)
    d["hours"] = num(jobs.htrab).groupby(jobs.pid).sum().reindex(d.index)
    d["earnings"] = num(inc.ing_tri).groupby(inc.pid).sum().reindex(d.index).fillna(0)
    return d


def work_per(y):
    code = lat.ENAHO[y]
    z = zipfile.ZipFile(lat.get(f"https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/{code}-Modulo05.zip",
                                lat.ROOT / "per_earn" / f"{code}-Modulo05.zip"))
    name = next(m for m in z.namelist() if m.lower().endswith("500.csv"))
    head = z.open(name).readline().decode("latin-1")
    clean = lambda c: re.sub(r"\W", "", c.lower())
    cash = ["i524a1", "i530a", "i538a1", "i541a"]
    use = {"conglome", "vivienda", "hogar", "codperso", "ocu500", "p546", "i513t", "i518", "i520", *cash}
    t = pd.read_csv(z.open(name), sep=max([",", ";", "\t"], key=head.count), encoding="latin-1", dtype=str,
                    usecols=lambda c: clean(c) in use)
    t.columns = [clean(c) for c in t]
    t["pid"] = t.conglome + "/" + t.vivienda + "/" + t.hogar + "/" + t.codperso
    t = t[num(t.ocu500).between(1, 4)].set_index("pid")
    d = pd.DataFrame({"employed": num(t.ocu500).eq(1), "unemployed": num(t.ocu500).eq(2), "student": num(t.p546).eq(4)})
    last = num(t.i513t).fillna(0) + num(t.i518).fillna(0)
    d["hours"] = num(t.i520).where(lambda h: h > 0, last)
    d["earnings"] = pd.concat([num(t[c]) for c in cash], axis=1).fillna(0).sum(axis=1)
    return d


def work_arg(y):
    t = lat.arg_raw(y, ["CODUSU", "NRO_HOGAR", "COMPONENTE", "CH10", "ESTADO", "PP3E_TOT", "PP3F_TOT", "P21", "TOT_P12"]
                    + (["PONDIIO"] if y > 2014 else []))
    t.index = t.CODUSU + "/" + t.NRO_HOGAR + "/" + num(t.COMPONENTE).astype(int).astype(str)
    t = t[num(t.ESTADO).isin([1, 2, 3])]
    hours = pd.concat([num(t[c]).where(lambda h: h < 999) for c in ("PP3E_TOT", "PP3F_TOT")], axis=1).sum(axis=1)
    main, other = num(t.P21), num(t.TOT_P12).fillna(0).clip(lower=0)
    return pd.DataFrame({"employed": num(t.ESTADO).eq(1), "unemployed": num(t.ESTADO).eq(2), "student": num(t.CH10).eq(1),
                         "hours": hours, "earnings": (main.fillna(0) + other).where(main.ne(-9)),
                         **({"w_earnings": num(t.PONDIIO)} if "PONDIIO" in t else {})})


READERS = {"Mexico": (lat.mex, work_mex), "Peru": (lat.per, work_per), "Argentina": (lat.arg, work_arg)}


def people(country, y):
    who, work = READERS[country]
    d = who(y)
    d = d[d.age.between(20, 39)]
    assert d.pid.is_unique, f"{country} {y}: repeated person ids"
    w = work(y)
    d = d.join(w[~w.index.duplicated()], on="pid", how="left")
    lost = d.employed.isna()
    print(f"{country} {y}: {len(d):,} people, {100 * lost.mean():.1f}% without employment data", flush=True)
    d = d[~lost].copy()
    if "w_earnings" not in d:
        d["w_earnings"] = d.w
    lo = d.age.astype(int) // 5 * 5
    d["band"] = lo.astype(str) + "-" + (lo + 4).astype(str)
    d["sex"] = d.sex.map(SEXES)
    emp, stu = d.employed.astype(bool), d.student.astype(bool)
    if "unemployed" in d:
        d["employment"] = np.select([emp & ((d.hours >= 35) | ~(d.hours > 0)), emp, d.unemployed.astype(bool), stu],
                                    EMPLOYMENT[:4], EMPLOYMENT[4])
    d["third"] = pd.Series(np.where(d.earnings.isna(), None, "No earnings"), index=d.index, dtype=object)
    for _, e in d[(d.earnings > 0) & (d.w_earnings > 0)].groupby(["sex", "band"]):
        e = e.sort_values("earnings", kind="stable")
        below = (e.w_earnings.cumsum() - e.w_earnings).groupby(e.earnings).transform("min") / e.w_earnings.sum()
        d.loc[e.index, "third"] = np.array(EARNINGS[1:], dtype=object)[(below * 3).astype(int).clip(0, 2)]
    return d


def row(d, total, w):
    """Share of the total, share with a partner, and their standard errors, which ignore the surveys' clustering."""
    s = d[w].sum()
    p, q = float((d[w] * d.partner).sum() / s), float(s / total[w].sum())
    neff, tneff = s ** 2 / (d[w] ** 2).sum(), total[w].sum() ** 2 / (total[w] ** 2).sum()
    return dict(couple_rate=100 * p, couple_se=100 * np.sqrt(p * (1 - p) / neff), share=100 * q,
                share_se=100 * np.sqrt(q * (1 - q) / tneff), n=len(d))


def year_rows(job):
    country, y = job
    d = people(country, y)
    out = []
    for (sex, band), a in d.groupby(["sex", "band"]):
        keys = dict(country=country, year=y, sex=sex, age=band)
        out.append({**keys, "breakdown": "all", "group": "All", **row(a, a, "w")})
        if "employment" in a:
            out += [{**keys, "breakdown": "employment", "group": g, **row(e, a, "w")} for g, e in a.groupby("employment")]
        k = a[a.third.notna() & (a.w_earnings > 0)]
        out += [{**keys, "breakdown": "earnings", "group": g, **row(e, k, "w_earnings")} for g, e in k.groupby("third")]
    return out


# ---------------------------------------------------------------- change between periods
def periods(t):
    """Mean of each period's years, with standard errors."""
    frames = []
    for c, pair in PERIODS.items():
        for i, years in enumerate(pair):
            g = t[(t.country == c) & t.year.isin(years)].groupby(["country", "sex", "age", "breakdown", "group"])
            m = g[["couple_rate", "share"]].mean()
            for k in ("couple_se", "share_se"):
                m[k] = np.sqrt(g[k].apply(lambda s: (s ** 2).sum())) / len(years)
            frames.append(m.assign(n=g.n.sum()).add_suffix(f"_{i}"))
    m = pd.concat([pd.concat(frames[::2]), pd.concat(frames[1::2])], axis=1).reset_index()
    for k, se in (("couple_rate", "couple_se"), ("share", "share_se")):
        m[f"{k}_change"] = m[f"{k}_1"] - m[f"{k}_0"]
        m[f"{k}_ci"] = 1.96 * np.hypot(m[f"{se}_0"], m[f"{se}_1"])
    return m


def shift_share(m):
    out = []
    for (c, sex, age), x in m[m.breakdown == "employment"].groupby(["country", "sex", "age"]):
        mix = ((x.share_1 - x.share_0) * (x.couple_rate_0 + x.couple_rate_1)).sum() / 200
        within = (x.share_0 + x.share_1) / 200 * (x.couple_rate_1 - x.couple_rate_0)
        full = within[x.group == "Employed full-time"].sum()
        out.append(dict(country=c, sex=sex, age=age, change=mix + within.sum(), employment_mix=mix,
                        within_groups=within.sum(), full_time=full))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- charts
def plot(t, breakdown, order, y, title, ytitle, top, phone_y=0):
    countries = list(YEARS)
    fig = make_subplots(rows=3, cols=4, shared_yaxes=True, shared_xaxes=True, vertical_spacing=0.07,
                        horizontal_spacing=0.025,
                        subplot_titles=[f"{c}, {b.replace('-', '–')}" for c in countries for b in BANDS])
    sexes = []
    t = t[t.breakdown == breakdown]
    for sex in SEXES.values():
        for i, c in enumerate(countries):
            for j, b in enumerate(BANDS):
                for g in order:
                    x = t[(t.sex == sex) & (t.country == c) & (t.age == b) & (t.group == g)]
                    if y == "couple_rate":
                        x = x[x.n >= MIN_N]
                    dash = NO_INCOME_LINE["dash"] if g == "No earnings" else None
                    hover = f"{c}, {sex.lower()} {b}, {g.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"
                    if y == "couple_rate":  # noisy enough to smooth, by noise(); the shares of people aren't
                        traces = trend_traces(x.year, x[y], name=g, color=COLORS[g], showlegend=i == j == 0,
                                              breaks=BREAKS[c], hovertemplate=hover, dash=dash)
                    else:
                        x = x.set_index("year")[y]
                        for b0 in BREAKS[c]:
                            x.loc[b0 - 0.5] = np.nan  # cuts the line
                        x = x.sort_index()
                        traces = [go.Scatter(x=x.index, y=x, name=g, legendgroup=g, showlegend=i == j == 0,
                                             mode="lines+markers", marker_size=4, line=dict(color=COLORS[g], width=1.8, dash=dash),
                                             hovertemplate=hover)]
                    for tr in traces:
                        tr.visible = sex == "Men"
                        fig.add_trace(tr, row=i + 1, col=j + 1)
                        sexes.append(sex)
    for i in (1, 2):  # 2020 interviews, wholly or partly by telephone
        for j in range(4):
            fig.add_vline(x=2019.5, line=dict(color="#666666", width=1, dash="dot"), row=i + 1, col=j + 1,
                          **(dict(annotation_text="By phone", annotation_position="bottom left",
                                  annotation_yshift=phone_y, annotation_font=dict(size=10, color="#666666")) if j == 3 else {}))
    fig.update_yaxes(ticksuffix="%", range=[0, top])
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_xaxes(dtick=10, tick0=2010, range=[2002, 2026], showticklabels=True)
    fig.update_layout(template="plotly_white", title=title, height=880, hovermode="closest", margin=dict(t=100),
                      legend=dict(orientation="h", y=-0.06),
                      updatemenus=[dict(type="buttons", direction="right", x=1, xanchor="right", y=1.05, yanchor="bottom",
                                        buttons=[dict(label=s, method="update", args=[{"visible": [k == s for k in sexes]}])
                                                 for s in SEXES.values()])])
    return fig


def noise(t):
    """Share of series passing the two tests in AGENTS.md for smoothing."""
    for b, y, top in (("earnings", "couple_rate", 90), ("employment", "couple_rate", 90), ("earnings", "share", 80),
                      ("employment", "share", 100)):
        r = [(noise_ratio(x.year, x[y], BREAKS[k[0]]), noise_ratio(x.year, x[y], BREAKS[k[0]], span=top))
             for k, x in t[t.breakdown == b].groupby(["country", "sex", "age", "group"])]
        print(b, y, f"zigzag {np.mean([a >= 0.1 for a, _ in r]):.0%}, both {np.mean([a >= 0.1 and v >= 0.02 for a, v in r]):.0%}")


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        t = pd.DataFrame([r for rows in ex.map(year_rows, [(c, y) for c, ys in YEARS.items() for y in ys]) for r in rows])
    t.round(3).to_csv(OUT / "coupling_by_earnings_latam.csv", index=False)
    m = periods(t)
    m.round(2).to_csv(OUT / "coupling_by_earnings_latam_change.csv", index=False)
    shift_share(m).round(2).to_csv(OUT / "coupling_by_earnings_latam_shift_share.csv", index=False)
    noise(t)
    write_html(plot(t, "earnings", EARNINGS, "couple_rate", "Living with a partner, by own earnings", "% with a partner", 100),
               OUT / "coupling_by_earnings_latam.html")
    write_html(plot(t, "earnings", EARNINGS, "share", "Share of all people in each earnings group", "% of age group", 80, 105),
               OUT / "earnings_groups_share_latam.html")
    write_html(plot(t, "employment", EMPLOYMENT, "couple_rate", "Living with a partner, by employment", "% with a partner", 100),
               OUT / "coupling_by_employment_latam.html")
    write_html(plot(t, "employment", EMPLOYMENT, "share", "Share of all people in each employment group", "% of age group", 100, 60),
               OUT / "employment_groups_share_latam.html")
