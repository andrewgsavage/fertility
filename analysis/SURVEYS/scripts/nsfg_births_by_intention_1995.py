"""US births by intention, abortions, sex and contraception under 30, NSFG 1995 to 2022-25.

Extends nsfg_pregnancy_breakdown.py (2006-10 on) back to the 1995 and 2002 rounds and on to 2022-23 and
2024-25 (pooled, half weight each; mostly web, so not comparable with earlier rounds), with the same
definitions: births in the three calendar years before the interview year, split by NSFG and scaled
to HFD birth rates for the same years; Guttmacher abortion rates for the same years; status at
interview; 2006-10 failure rates (Sundaram et al. 2017) at every date. Intervals: Rao-Wu bootstrap.

NCHS finds the 1995 intention answers unreliable (NHSR 55, technical notes: a skip error left too many
births intended), so the split of births in 1992-94 is from mothers interviewed in 2002. The 1995
answers are kept as period "1995, as reported then".

The 2022-25 rounds describe the same births differently (births 2012-18: fewer mistimed, more unwanted and
more intended than in 2015-19), so births in 2019-24 are compared with births in 2012-18 recalled in the
same rounds (period "2022-25, births 2012-18"), as intended and unintended only. Their status answers
(never had sex, sterile) also break, so charts and page leave them out.

1995 sampling units are NHIS collapsed strata (COL_STR) and panels (PANEL), taken as PSUs.

Inputs: data_dir("SURVEYS")/nsfg: 1995FemRespData.dat, 2002FemResp.dat and .dct,
  NSFG-2022-2023-FemRespPUFData.sas7bdat, NSFG_2024_2025_FemRespPUFData.sas7bdat
  (https://ftp.cdc.gov/pub/Health_Statistics/NCHS/NSFG/), and the files read
  by nsfg_pregnancy_breakdown.py; HFD asfrRR.txt; Guttmacher appendix tables.
Outputs: analysis/SURVEYS/outputs/nsfg_births_by_intention_1995.csv, nsfg_long_*.html, and the 2006-10 to 2015-19
  versions nsfg_births_by_intention.html and nsfg_abortion_test.html
"""

import sys

import numpy as np
import pandas as pd
from plotly.subplots import make_subplots

import nsfg_pregnancy_breakdown as base
from common.hfd import age_to_int, load_asfr, read_hfd
from common.paths import outputs_dir
from common.plotting import write_html
from nsfg_measures import DIR, read

OUT = outputs_dir("SURVEYS")
AGES, KINDS, STATUS, FAIL = base.AGES, base.KINDS, base.STATUS, base.FAIL
PERIODS = ["1995", "2002", "2006–10", "2011–15", "2015–19", "2022–25"]
WEB = "2022–25"
RECALL = "2022–25, births 2012–18"
BIRTHS = {"1995": "1992–94", "2002": "1999–2002", "2006–10": "2003–09", "2011–15": "2008–14", "2015–19": "2012–18",
          WEB: "2019–24"}
PAIRS = [("1995", "2002"), ("2002", "2006–10"), ("2006–10", "2015–19"), ("1995", "2006–10"), ("1995", "2015–19"), (RECALL, WEB)]
REPS = 300
# CDC Abortion Surveillance 2022 (PMC11616987), % of abortions by known age, same 43 areas each year.
CDC_SHARE = {2019: (8.7, 27.9, 29.3), 2020: (8.3, 28.2, 29.3), 2021: (8.2, 28.5, 28.7), 2022: (8.5, 28.5, 28.2)}
# Guttmacher abortions per 1,000 women 15-44 relative to 2020: 15.9 in 2023 and 16.7 in 2024 against 16.7 / 1.16 in 2020
# (fact sheet, 2026); 2021 and 2022 are interpolated.
NATIONAL = {2020: 1, 2023: 15.9 / (16.7 / 1.16), 2024: 1.16}
ASKED_1995 = "1995, as reported then"
# Method codes to the 2006-10 scheme (1995: SAS setup file; 2002: Stata label file)
CODES = {"1995": {4: 5, 5: 6, 6: 9, 7: 10, 8: 11, 9: 12, 10: 13, 11: 14, 12: 15, 13: 16, 14: 17, 15: 18,
                  16: 19, 17: 20, 18: 21, 19: 22},
         "2002": {8: 9, 9: 10, 10: 11, 11: 12, 12: 13, 13: 14, 14: 15, 15: 16, 16: 17, 17: 18, 18: 19, 19: 20,
                  20: 21, 21: 22}}


def finish(d, period):
    d["constat1"] = d.constat1.map(lambda c: CODES[period].get(c, c))
    d["period"] = d["wave"] = period
    d["stratum"] = period + "/" + d.sest.astype(int).astype(str)
    d["psu"] = d.stratum + "/" + d.secu.astype(int).astype(str)
    d["year"], d["month"] = 1900 + (d.cmintvw - 1) // 12, (d.cmintvw - 1) % 12 + 1
    for c in [c for c in d if c.startswith("datend")]:
        i = c[6:]
        d[c] = 1900 + (d[c] - 1) // 12
        d["ageprg" + i] = d["ageprg" + i] // 100
    return d


def extend_abortions(abort, hold=None):
    """Abortion rates by age to 2024: national rate x age shares / women's age shares, scaled to Guttmacher's 2020
    rates. Age shares after 2022 (or after `hold`) stay at the last year's. Rates to 2020 are unchanged."""
    e = read_hfd("exposRR.txt", ["code", "year", "age", "women"])
    e["age"] = age_to_int(e.age)
    e = e[(e.code == "USA") & e.age.between(15, 44)]
    total = e.groupby("year").women.sum()
    nat = pd.Series(NATIONAL).reindex(range(2020, 2025)).interpolate()
    out = {}
    for i, (a, (lo, hi)) in enumerate(AGES.items()):
        pop = e[e.age.between(lo, hi)].groupby("year").women.sum() / total
        cdc = pd.Series({y: v[i] for y, v in CDC_SHARE.items() if y <= (hold or 2022)}).reindex(range(2020, 2025)).ffill()
        rel = nat * cdc / pop.reindex(range(2020, 2025)).ffill()
        out[a] = pd.concat([abort[a].loc[:2020], (abort[a][2020] * rel / rel[2020]).loc[2021:]])
    return out


def load_1995():
    cols = dict(ager=(10880, 10881), rmarital=(11757, 11757), hadsex=(11834, 11834), sex3mo=(11931, 11931),
                constat1=(11934, 11935), cmintvw=(12360, 12363), sest=(12347, 12348), secu=(12349, 12349),
                w=(12350, 12359))
    for k in range(15):
        i = f"{k + 1:02d}"
        cols["outcom" + i] = (11306 + k, 11306 + k)
        cols["datend" + i] = (11456 + 4 * k, 11459 + 4 * k)
        cols["ageprg" + i] = (11546 + 4 * k, 11549 + 4 * k)
        cols["wantrp" + i] = (11995 + k, 11995 + k)
    lines = (DIR / "1995FemRespData.dat").read_bytes().split(b"\n")
    lines = [x for x in lines if x.strip()]
    d = pd.DataFrame({c: [x[a - 1:b].decode("latin1") for x in lines] for c, (a, b) in cols.items()})
    return finish(d.apply(pd.to_numeric, errors="coerce"), "1995")


def load_2002():
    f, s = "2002FemResp.dat", "2002FemResp.dct"
    spec = (DIR / s).read_text("latin1").lower()
    k = [f"{i:02d}" for i in range(1, 31) if f" outcom{i:02d} " in spec]
    cols = ["ager", "rmarital", "hadsex", "sex3mo", "constat1", "cmintvw", "sest", "secu_r", "finalwgt"]
    cols += [v + i for v in ("outcom", "datend", "ageprg", "wantrp") for i in k]
    return finish(read(f, s, cols).rename(columns={"finalwgt": "w", "secu_r": "secu"}), "2002")


def load_web():
    out = []
    for f, w, wave in (("NSFG-2022-2023-FemRespPUFData.sas7bdat", "wgt2022_2023", "2022-2023"),
                       ("NSFG_2024_2025_FemRespPUFData.sas7bdat", "wgt2024_2025", "2024-2025")):
        d = pd.read_sas(DIR / f, encoding="latin1")
        d.columns = d.columns.str.lower()
        k = [i for i in range(1, 31) if f"outcom{i}" in d]
        cols = ["ager", "rmarital", "hadsex", "sex3mo", "constat1", "cmintvw", "vest", "vecl", w]
        x = d[cols + [f"{v}{i}" for v in ("outcom", "datend", "ageprg", "wantrp") for i in k]].copy()
        x = x.rename(columns={"vest": "sest", "vecl": "secu", w: "w",
                              **{f"{v}{i}": f"{v}{i:02d}" for v in ("outcom", "datend", "ageprg", "wantrp") for i in k}})
        x["w"] /= 2
        x["period"], x["wave"] = WEB, wave
        x["stratum"] = wave + "/" + x.sest.astype(int).astype(str)
        x["psu"] = x.stratum + "/" + x.secu.astype(int).astype(str)
        x["year"], x["month"] = 1900 + (x.cmintvw - 1) // 12, (x.cmintvw - 1) % 12 + 1
        out.append(x)
    return pd.concat(out, ignore_index=True)


def births_from(d, window):
    """Births in the window, with those before the 1995 round taken from the 2002 round's histories."""
    b = base.births(d, window).dropna(subset=["want"])
    b.loc[b.period == "1995", "period"] = ASKED_1995
    rows = []
    e02 = d[d.period == "2002"]
    for c in [c for c in d if c.startswith("outcom")]:
        i = c[6:]
        e = e02[(e02[c] == 1) & e02["datend" + i].between(1995 - window, 1994)]
        rows.append(pd.DataFrame(dict(i=e.index, age=e["ageprg" + i], want=e["wantrp" + i].map(base.INTENT),
                                      w=e.w, period="1995", wave="2002")))
    web = d[d.period == WEB]
    for c in [c for c in d if c.startswith("outcom")]:
        i = c[6:]
        e = web[(web[c] == 1) & web["datend" + i].between(2012, 2018)]
        rows.append(pd.DataFrame(dict(i=e.index, age=e["ageprg" + i], want=e["wantrp" + i].map(base.INTENT),
                                      w=e.w, period=RECALL, wave="2022-25")))
    return pd.concat([b, *rows], ignore_index=True).dropna(subset=["want"])


def pregnancies(res, p, a):
    n = res["pregnancies", p, a] = res["births All", p, a] + res["abortions", p, a]
    for k, m in (("Intended", "births Intended"), ("Unintended", "births Unintended"), ("Abortion", "abortions")):
        res["pregnancy share " + k, p, a] = 100 * res[m, p, a] / n


def analyse(d, b, ex, hfd, abort, w, window):
    res = {}
    b = b.assign(w=w[b.i].to_numpy())
    for p in PERIODS:
        inp = (d.period == p).to_numpy()
        g, bp, gw = d[inp], b[b.period == p], w[inp]
        for a, (lo, hi) in AGES.items():
            x = bp[(bp.age <= hi) & (bp.age >= (0 if lo == 15 else lo))]
            py, births, aborted = 0.0, 0.0, 0.0
            for j in range(1, window + 1):
                e = ex[a, j][inp] * gw.to_numpy()
                py += e.sum()
                births += (e * (g.year - j).map(hfd[a]).to_numpy()).sum()
                aborted += (e * (g.year - j).map(abort[a]).to_numpy()).sum()
            rate, abr = births / py, aborted / py
            if p == "1995":  # same rate, split by what mothers said in 1995; NSFG's rate from the same women
                y = b[b.period == ASKED_1995]
                y = y[(y.age <= hi) & (y.age >= (0 if lo == 15 else lo))]
                res.update({("births " + k, ASKED_1995, a): rate * y.w[y.want == k].sum() / y.w.sum() for k in KINDS})
                res["birth rate NSFG/HFD", p, a] = 1000 * y.w.sum() / py / rate
            else:
                res["birth rate NSFG/HFD", p, a] = 1000 * x.w.sum() / py / rate
            res["births All", p, a], res["abortions", p, a] = rate, abr
            for k in KINDS:
                res["births " + k, p, a] = rate * x.w[x.want == k].sum() / x.w.sum()
            un = res["births Unintended", p, a] = rate - res["births Intended", p, a]
            res["unintended pregnancies", p, a] = un + abr
            res["unintended share of births", p, a] = 100 * un / rate
            res["abortion share of unintended", p, a] = 100 * abr / (un + abr)
            pregnancies(res, p, a)
            m = g.ager.between(lo, hi).to_numpy()
            st, sw = g.status[m], gw[m]
            sh = {s: sw[st == s].sum() / sw.sum() for s in STATUS}
            res.update({("status " + s, p, a): 100 * v for s, v in sh.items()})
            res["risk", p, a] = 10 * (sum(sh[k] * v for k, v in FAIL.items()) + sh[base.NOMETHOD] * 40)
    for a, (lo, hi) in AGES.items():  # births 2012-18 again, as described in 2022-25
        x = b[(b.period == RECALL) & (b.age <= hi) & (b.age >= (0 if lo == 15 else lo))]
        rate = res["births All", "2015–19", a]
        res["births All", RECALL, a] = rate
        for k in KINDS:
            res["births " + k, RECALL, a] = rate * x.w[x.want == k].sum() / x.w.sum()
        res["births Unintended", RECALL, a] = rate - res["births Intended", RECALL, a]
        res["unintended share of births", RECALL, a] = 100 * res["births Unintended", RECALL, a] / rate
        abr = res["abortions", RECALL, a] = res["abortions", "2015–19", a]
        un = res["unintended pregnancies", RECALL, a] = res["births Unintended", RECALL, a] + abr
        res["abortion share of unintended", RECALL, a] = 100 * abr / un
        pregnancies(res, RECALL, a)
        for k in ("abortion share of unintended", "pregnancy share Intended", "pregnancy share Unintended", "pregnancy share Abortion"):
            res["points " + k, f"{RECALL} to {WEB}", a] = res[k, WEB, a] - res[k, RECALL, a]
    for p, q in PAIRS:
        for a in AGES:
            for m in ("births All", "births Intended", "births Unintended", "abortions", "unintended pregnancies", "risk"):
                if p == RECALL and m == "risk":
                    continue
                res["change " + m, f"{p} to {q}", a] = 100 * (res[m, q, a] / res[m, p, a] - 1)
            part = (res["births Unintended", q, a] - res["births Unintended", p, a]) / res["births All", p, a]
            res["part Unintended", f"{p} to {q}", a] = 100 * part
            res["part Intended", f"{p} to {q}", a] = res["change births All", f"{p} to {q}", a] - 100 * part
    return res


def estimate(d, hfd, abort, window):
    b, ex = births_from(d, window), base.exposure(d, window)
    for a, (lo, hi) in AGES.items():
        print(f"births, {window} years,", a, b[b.age.between(0 if lo == 15 else lo, hi)].groupby("period").size().to_dict())
    est = analyse(d, b, ex, hfd, abort, d.w, window)
    rng = np.random.default_rng(1)
    old, web, rng_web = d[d.period != WEB], d[d.period == WEB], np.random.default_rng(2)  # separate draws
    r = pd.DataFrame([analyse(d, b, ex, hfd, abort, pd.concat([base.bootstrap_weights(old, rng), base.bootstrap_weights(web, rng_web)]), window)
                      for _ in range(REPS)])
    return pd.DataFrame([dict(window=window, measure=k[0], period=k[1], age=k[2], value=v,
                              low=r[k].quantile(0.025), high=r[k].quantile(0.975)) for k, v in est.items()])


def checks(d):
    b = base.births(d, 5)
    print("5 years, all ages: NCHS intended 69.4 (1995), 65.1 (2002)", {p: round(float(
        100 * np.average(x.want == "Intended", weights=x.w)), 1) for p, x in b.dropna(subset=["want"]).groupby("period")})
    print("NCHS 2002: 21.6/56.9/21.4 at 15-19, 56.0/26.9/17.2 at 20-24")
    e02 = births_from(d, 3)
    e02 = e02[e02.period == "1995"]
    print("births 1992-94 recalled in 2002, all ages, intended", round(float(100 * np.average(e02.want == "Intended", weights=e02.w)), 1))
    print("Data Brief 539 and 2024-25 method checks")
    for p in ("1995", "2002", WEB):
        for lo, hi in ((0, 19), (20, 24), (25, 44)):
            x = b[(b.period == p) & b.age.between(lo, hi)]
            print("5 years", p, lo, hi, len(x), {k: round(float(100 * x.w[x.want == k].sum() / x.w.sum()), 1) for k in KINDS})
        y = d[(d.period == p)]
        print(p, "weighted 15-44 women, m", round(y.w.sum() / 1e6, 1), "interview years", y.year.value_counts().to_dict())
        for lo, hi in ((15, 44), (15, 19), (20, 24), (25, 29)):
            z = y[y.ager.between(lo, hi)]
            print("  ", lo, hi, {n: round(float(100 * z.w[f(z.constat1)].sum() / z.w.sum()), 1) for n, f in {
                "any": lambda c: c < 30, "pill": lambda c: c == 6, "condom": lambda c: c == 12,
                "fem. ster.": lambda c: c == 1, "male ster.": lambda c: c == 2, "IUD": lambda c: c == 10,
                "injectable": lambda c: c.isin([4, 5]), "implant": lambda c: c == 3}.items()})
        print("   psus", y.psu.nunique(), "strata", y.stratum.nunique(), "single", (y.groupby("stratum").psu.nunique() == 1).sum())


WHEN = {"1995": 1993, "2002": 2000.5, "2006–10": 2006, "2011–15": 2011, "2015–19": 2015, WEB: 2021.5}  # middle of BIRTHS


LEGEND = dict(orientation="h", yref="container", y=0.01, yanchor="bottom", x=0)  # clear of the slanted year labels


def rate_lines(t, periods, series, title, name, ytitle="Per 1,000 women per year", unit=" per 1,000"):
    """One panel per age: births (or pregnancies) per 1,000 women over time."""
    top = 1.08 * t[t.measure.isin(series) & t.period.isin(periods)].value.max()
    fig = make_subplots(1, 3, subplot_titles=[f"Women {a}" for a in AGES], shared_yaxes=True, horizontal_spacing=0.06)
    x = [WHEN[p] for p in periods]
    for i, a in enumerate(AGES, 1):
        v = {m: t[(t.measure == m) & (t.age == a)].set_index("period").value[periods] for m in series}
        for m, (n, c, dash) in series.items():
            fig.add_scatter(x=x, y=v[m], mode="lines+markers", name=n, legendgroup=n, showlegend=i == 1,
                            line=dict(color=c, width=2.5, dash=dash), marker=dict(size=7), row=1, col=i,
                            customdata=[BIRTHS[p] for p in periods],
                            hovertemplate=n + ", %{customdata}: %{y:.0f}" + unit + "<extra></extra>")
    pad = 0.06 * (x[-1] - x[0])
    fig.update_yaxes(range=[-0.02 * top, top], showgrid=True)
    fig.update_yaxes(ticksuffix="%" if unit == "%" else "")
    fig.update_yaxes(title=ytitle, col=1)
    fig.update_xaxes(range=[x[0] - pad, x[-1] + pad], tickvals=x, ticktext=[BIRTHS[p] for p in periods], tickangle=-45,
                     showgrid=False)
    fig.update_layout(title=title, template="plotly_white", margin=dict(t=80, l=60, r=20, b=150), legend=LEGEND)
    write_html(fig, OUT / f"{name}.html")


RECENT = {"births Intended": ("Births, wanted then", "#1f5fa8"), "births Unintended": ("Births, wanted later or not wanted", "#b2182b"),
          "abortions": ("Abortions", "#7b5ea7")}
ENDED = {"births Unintended": ("Ended in birth", "#b2182b"), "abortions": ("Ended in abortion", "#7b5ea7")}


def recent_lines(t, series, title, name, ytitle, unit, top):
    """Lines per age and interview group, so the 2022-25 rounds stay apart from the earlier ones."""
    fig = make_subplots(1, 3, subplot_titles=[f"Women {a}" for a in AGES], shared_yaxes=True, horizontal_spacing=0.06)
    for m, (n, c) in series.items():
        for ps, who, dash in ((PERIODS[2:5], "interviewed 2006–19", "solid"), ([RECALL, WEB], "interviewed 2022–25", "dash")):
            if m == "abortions":
                who = "counted" if dash == "solid" else "estimated after 2020"
            x = [WHEN.get(p, WHEN["2015–19"]) for p in ps]
            when = [BIRTHS.get(p, "2012–18") for p in ps]
            for i, a in enumerate(AGES, 1):
                y = t[(t.measure == m) & (t.age == a)].set_index("period").value[ps]
                fig.add_scatter(x=x, y=y, mode="lines+markers", name=n, legendgroup=m, showlegend=i == 1 and dash == "solid",
                                line=dict(color=c, width=2.5, dash=dash), row=1, col=i, customdata=when,
                                marker=dict(size=8, symbol="circle" if dash == "solid" else "circle-open", line=dict(width=2, color=c)),
                                hovertemplate=n + ", %{customdata}, " + who + ": %{y:.0f}" + unit + "<extra></extra>")
    for who, dash, mark in (("Interviewed 2006–19", "solid", "circle"), ("Interviewed 2022–25", "dash", "circle-open")):
        fig.add_scatter(x=[None], y=[None], mode="lines+markers", name=who, line=dict(color="#777777", width=2.5, dash=dash),
                        marker=dict(size=8, symbol=mark, line=dict(width=2, color="#777777")), row=1, col=1)
    fig.update_yaxes(range=[-0.02 * top, top], ticksuffix="%" if unit == "%" else "")
    fig.update_yaxes(title=ytitle, col=1)
    fig.update_xaxes(tickvals=[WHEN[p] for p in PERIODS[2:]], ticktext=[BIRTHS[p] for p in PERIODS[2:]], tickangle=-45, showgrid=False)
    fig.update_layout(title=title, template="plotly_white", margin=dict(t=80, l=60, r=20, b=150), legend=LEGEND)
    write_html(fig, OUT / f"{name}.html")


def as_share(t, measures, of):
    x = t[t.measure.isin(measures)].merge(t[t.measure == of][["period", "age", "value"]], on=["period", "age"], suffixes=("", "_all"))
    return x.assign(value=100 * x.value / x.value_all)


def plots(t):
    t = t[t.window == 3]
    births = {"births All": ("All births", "#444444", "dot"), "births Intended": ("Wanted then", "#1f5fa8", "solid"),
              "births Mistimed": ("Wanted later", "#d9772b", "solid"), "births Unwanted": ("Not wanted", "#b2182b", "solid")}
    ended = {"unintended pregnancies": ("All unintended pregnancies", "#444444", "dot"),
             "births Unintended": ("Ended in birth", "#b2182b", "solid"), "abortions": ("Ended in abortion", "#7b5ea7", "solid")}
    for periods, b, e in ((PERIODS[:5], "nsfg_long_births", "nsfg_long_pregnancies"),
                          (PERIODS[2:5], "nsfg_births_by_intention", "nsfg_abortion_test")):
        rate_lines(t, periods, births, "US births, by whether the mother had wanted a baby then", b)
        shares = t[t.measure.isin(["births " + k for k in KINDS])].merge(
            t[t.measure == "births All"][["period", "age", "value"]], on=["period", "age"], suffixes=("", "_all"))
        shares["value"] = 100 * shares.value / shares.value_all
        rate_lines(shares, periods, {m: x for m, x in births.items() if m != "births All"},
                   "Share of US births, by whether the mother had wanted a baby then", b + "_share", "% of births", "%")
        rate_lines(t, periods, ended, "How unintended pregnancies ended, US", e)

    intent = {m: (n.replace("Births, w", "W"), c) for m, (n, c) in RECENT.items() if m != "abortions"}
    wanted = "by whether the mother had wanted a baby then"
    recent_lines(t, intent, f"US births, {wanted}", "nsfg_long_recent", "Per 1,000 women per year", " per 1,000", 95)
    recent_lines(as_share(t, intent, "births All"), intent, f"Share of US births, {wanted}", "nsfg_long_recent_share",
                 "% of births", "%", 100)
    recent_lines(t, RECENT, "US pregnancies: births by intention, and abortions", "nsfg_recent_pregnancies",
                 "Per 1,000 women per year", " per 1,000", 95)
    recent_lines(as_share(t, RECENT, "pregnancies"), RECENT, "Share of US pregnancies: births by intention, and abortions",
                 "nsfg_recent_pregnancies_share", "% of births and abortions", "%", 100)
    recent_lines(t, {"unintended pregnancies": ("All unintended pregnancies", "#444444"), **ENDED}, "Unintended pregnancies, US",
                 "nsfg_recent_unintended", "Per 1,000 women per year", " per 1,000", 100)
    recent_lines(as_share(t, ENDED, "unintended pregnancies"), ENDED, "How unintended pregnancies ended, US",
                 "nsfg_recent_unintended_share", "% of unintended pregnancies", "%", 100)

    fig = make_subplots(1, 3, subplot_titles=[f"Women {a}" for a in AGES], shared_yaxes=True)
    colors = ["#d9d9d9", "#bdbdbd", "#4c72b0", "#7f7f7f", "#1b7837", "#5aae61", "#a6dba0", "#fee08b", "#f46d43", "#a50026"]
    for s, c in zip(STATUS, colors):
        for i, a in enumerate(AGES, 1):
            y = t[(t.measure == "status " + s) & (t.age == a)].set_index("period").value[PERIODS[:5]]
            fig.add_bar(x=PERIODS[:5], y=y, name=s, marker_color=c, legendgroup=s, showlegend=i == 1, row=1, col=i,
                        hovertemplate=s + ", %{x}: %{y:.1f}%<extra></extra>")
    fig.update_layout(barmode="stack", title="Sex and contraception at interview, US women", template="plotly_white",
                      margin=dict(t=90, r=20), legend=dict(x=1.02, y=1))
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(type="category", tickangle=-45)
    write_html(fig, OUT / "nsfg_long_status.html")


def main():
    d = pd.concat([load_1995(), load_2002(), base.load(), load_web()], ignore_index=True)
    d["status"] = base.status(d)
    print("no status:", d[d.status.isna()].period.value_counts().to_dict(), d[d.status.isna()].constat1.value_counts().to_dict())
    checks(d)
    asfr = load_asfr(("USA",))
    hfd = {a: 1000 * asfr[asfr.age.between(lo, hi)].groupby("year").asfr.mean() for a, (lo, hi) in AGES.items()}
    abort, _ = base.abortion_rates()
    for n, x in (("shares to 2022", extend_abortions(abort)), ("shares held at 2020", extend_abortions(abort, 2020))):
        print("abortion rates", n, {a: x[a].loc[2019:].round(1).to_dict() for a in AGES})
    abort = extend_abortions(abort)
    t = pd.concat([estimate(d, hfd, abort, 3), estimate(d, hfd, abort, 5)], ignore_index=True)
    t.to_csv(OUT / "nsfg_births_by_intention_1995.csv", index=False, float_format="%.4g", encoding="utf-8", lineterminator="\n")
    plots(t)
    return t


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = main()
    for (win, m), g in t.groupby(["window", "measure"], sort=False):
        print(f"\n{m} [window {win}]")
        for a, h in g.groupby("age"):
            print("  ", a, " | ".join(f"{x.period}: {x.value:.1f} ({x.low:.1f}–{x.high:.1f})" for x in h.itertuples()))
