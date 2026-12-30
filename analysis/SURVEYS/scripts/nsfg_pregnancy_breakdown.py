"""US fall in young births, 2006-10 to 2015-19 (NSFG): births by intention, and the risk of an
unintended pregnancy split into sex, exposure and contraceptive method.

Births: NSFG women's births in the three calendar years before the interview year, by age when the
pregnancy ended, split by whether the mother says she wanted it then. The shares are applied to the
HFD birth rate for the same years. (Abortions are badly under-reported in NSFG, so pregnancies are
not counted from it.)

Risk: each woman's status at interview; 12-month typical-use failure rates from Sundaram et al. 2017
(table 1). Intervals: Rao-Wu bootstrap of PSUs within strata.

Abortions: national rates by age and year (Guttmacher, provider counts; age and year of the
abortion). Every abortion is counted as ending an unintended pregnancy.

Status at interview is also given for 2022-23 and 2024-25, which are mostly web interviews. They are kept out of the
risk calculation and drawn after a gap.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py); HFD asfrRR.txt;
  data_dir("SURVEYS")/guttmacher/pregnancies-births-abortions-us-1973-2020-appendix-tables.xlsx, from
  https://www.guttmacher.org/report/pregnancies-births-abortions-in-united-states-1973-2020
Output: analysis/SURVEYS/outputs/nsfg_pregnancy_breakdown.csv and nsfg_*.html charts
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import load_asfr
from common.paths import data_dir, outputs_dir
from common.plotting import write_html
from nsfg_measures import DIR, WAVES, read

OUT = outputs_dir("SURVEYS")
PERIODS = {"2006–10": ["2006-2010"], "2011–15": ["2011-2013", "2013-2015"],
           "2015–19": ["2015-2017", "2017-2019"]}
WEB = {"2022–23": ("NSFG-2022-2023-FemRespPUFData.sas7bdat", "wgt2022_2023"),
       "2024–25": ("NSFG_2024_2025_FemRespPUFData.sas7bdat", "wgt2024_2025")}
FIRST, LAST = "2006–10", "2015–19"
AGES = {"15–19": (15, 19), "20–24": (20, 24), "25–29": (25, 29)}
INTENT = {1: "Intended", 2: "Intended", 4: "Intended", 3: "Mistimed", 5: "Unwanted", 6: "Intended"}  # as NCHS
KINDS = ["Intended", "Mistimed", "Unwanted"]
WINDOW = 3
REPS = 300
# 12-month failure, typical use, corrected for abortion under-reporting (Sundaram et al. 2017, table 1)
FAIL = {"LARC": 1.4, "Injectable": 4.0, "Pill, patch or ring": 7.2, "Condom": 12.6,
        "Withdrawal and other": 19.9}
NONE = {"none 40%": 40.0, "none 85%": 85.0}  # assumed pregnancy rate with no method
METHOD = {3: "LARC", 10: "LARC", 4: "Injectable", 5: "Injectable", 6: "Pill, patch or ring",
          7: "Pill, patch or ring", 8: "Pill, patch or ring", 12: "Condom"}
PREG, NEVER, RECENT, STERILE, NOMETHOD = ("Pregnant, postpartum or trying", "Never had sex",
                                          "No sex in past 3 months", "Sterile", "No method")
STATUS = [NEVER, RECENT, PREG, STERILE, *FAIL, NOMETHOD]
FACTORS = {"Ever had sex": "f_ever", "Sex in past 3 months": "f_active",
           "Not pregnant, trying or sterile": "f_exposed"}


def load():
    out = []
    for label, waves in PERIODS.items():
        for wave in waves:
            f, s, _, _, w = WAVES[wave]
            spec = (DIR / s).read_text("latin1").lower()
            k = [f"{i:02d}" for i in range(1, 31) if f" outcom{i:02d} " in spec]
            cols = ["ager", "rmarital", "hadsex", "sex3mo", "constat1", "cmintvw", "sest", "secu", w]
            cols += [v + i for v in ("outcom", "datend", "ageprg", "wantrp") for i in k]
            d = read(f, s, cols).rename(columns={w: "w"})
            d["w"] /= len(waves)
            d["period"], d["wave"] = label, wave
            d["stratum"] = wave + "/" + d.sest.astype(int).astype(str)
            d["psu"] = d.stratum + "/" + d.secu.astype(int).astype(str)
            d["year"], d["month"] = 1900 + (d.cmintvw - 1) // 12, (d.cmintvw - 1) % 12 + 1
            century = d["datend01"].max() < 1800  # century months before 2015, years after
            for i in k:
                if century:
                    d["datend" + i] = 1900 + (d["datend" + i] - 1) // 12
                    d["ageprg" + i] = d["ageprg" + i] // 100  # hundredths of a year
            out.append(d)
    return pd.concat(out, ignore_index=True)


def births(d, window):
    """One row per birth in the window, with the woman's row index (i)."""
    rows = []
    for k in range(1, 31):
        i = f"{k:02d}"
        if "outcom" + i not in d:
            break
        e = d[(d["outcom" + i] == 1) & (d.year - d["datend" + i]).between(1, window)]
        rows.append(pd.DataFrame(dict(i=e.index, age=e["ageprg" + i], want=e["wantrp" + i].map(INTENT),
                                      w=e.w, period=e.period, wave=e.wave)))
    return pd.concat(rows, ignore_index=True)


def exposure(d, window):
    """Years spent in each age group, by woman and years before the interview year."""
    out = {}
    u = (np.arange(12) + 0.5) / 12
    for a, (lo, hi) in AGES.items():
        for j in range(1, window + 1):
            e = np.zeros(len(d))
            for c in range(1, 13):
                t = ((d.month - c) + 12 * j).to_numpy() / 12
                age = np.floor(d.ager.to_numpy()[:, None] + u[None, :] - t[:, None])
                e += ((age >= lo) & (age <= hi)).mean(axis=1) / 12
            out[a, j] = e
    return out


def guttmacher(table):
    """Appendix table as a year x age-group frame of numbers."""
    f = data_dir("SURVEYS") / "guttmacher" / "pregnancies-births-abortions-us-1973-2020-appendix-tables.xlsx"
    g = pd.read_excel(f, sheet_name=f"Table {table}", header=None)
    g.columns = ["year"] + [str(c).strip() for c in g.iloc[3, 1:]]
    g = g[pd.to_numeric(g.year, errors="coerce").between(1973, 2020)].set_index("year")
    return g.map(lambda v: float(str(v).replace(",", "").strip("*†‡ "))).rename(index=int)


def abortion_rates():
    """Abortions per 1,000 women by age group and year; and births, for a check against HFD."""
    ab_rate, ab_n, b_rate, b_n = (guttmacher(k) for k in (3, 4, 6, 7))
    out = []
    for rate, n in ((ab_rate, ab_n), (b_rate, b_n)):
        women = 1000 * n / rate
        teen = ["15–17", "18–19"]
        out.append({"15–19": 1000 * n[teen].sum(axis=1) / women[teen].sum(axis=1),
                    "20–24": rate["20–24"], "25–29": rate["25–29"]})
    return out


def status(d):
    m = d.constat1
    s = m.map(METHOD)
    s[m.isin([9, 11]) | m.between(13, 22)] = "Withdrawal and other"
    s[m.isin([40, 41, 42])] = NOMETHOD
    s[d.sex3mo == 2] = RECENT
    s[d.hadsex == 2] = NEVER
    s[m.isin([1, 2]) | m.between(33, 38)] = STERILE
    s[m.isin([30, 31, 32])] = PREG
    return s


def load_web():
    out = []
    for label, (f, w) in WEB.items():
        d = read(f, None, ["ager", "rmarital", "hadsex", "sex3mo", "constat1", "pst4wksx", "ftfmode", "vest", "vecl", w])
        d = d.rename(columns={w: "w"})
        d["period"] = label
        d["stratum"] = label + "/" + d.vest.astype(int).astype(str)
        d["psu"] = d.stratum + "/" + d.vecl.astype(int).astype(str)
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d["status"] = status(d)
    return d


def web_status(d, reps=REPS):
    """Status shares in the web-era rounds, with intervals, in the layout of estimate()."""
    def shares(w):
        res = {}
        for p in WEB:
            for a, (lo, hi) in AGES.items():
                on = (d.period == p) & d.ager.between(lo, hi)
                tot = w[on].sum()
                res.update({("status " + s, p, a): 100 * w[on & (d.status == s)].sum() / tot for s in STATUS})
                res["in a couple", p, a] = 100 * w[on & d.rmarital.isin([1, 2])].sum() / tot
                res["trying", p, a] = 100 * w[on & (d.constat1 == 31)].sum() / tot
        return res
    est = shares(d.w)
    rng = np.random.default_rng(1)
    r = pd.DataFrame([shares(bootstrap_weights(d, rng)) for _ in range(reps)])
    return pd.DataFrame([dict(window=WINDOW, measure=k[0], period=k[1], age=k[2], value=v,
                              low=r[k].quantile(0.025), high=r[k].quantile(0.975)) for k, v in est.items()])


def bootstrap_weights(d, rng):
    factor = {}
    for _, g in d.groupby("stratum").psu:
        p = g.unique()
        n = len(p)
        if n < 2:
            factor[p[0]] = 1.0
            continue
        draw = rng.choice(p, n - 1)
        factor.update({x: (draw == x).sum() * n / (n - 1) for x in p})
    return d.w * d.psu.map(factor)


def analyse(d, b, ex, hfd, abort, w, window):
    res = {}
    d = d.assign(w=w)
    b = b.assign(w=w[b.i].to_numpy())
    for p in PERIODS:
        inp = (d.period == p).to_numpy()
        g, bp = d[inp], b[b.period == p]
        for a, (lo, hi) in AGES.items():
            x = bp[(bp.age <= hi) & (bp.age >= (0 if lo == 15 else lo))]
            py, weighted, aborted = 0.0, 0.0, 0.0
            for j in range(1, window + 1):
                e = (ex[a, j] * d.w.to_numpy())[inp]
                py += e.sum()
                weighted += (e * (g.year - j).map(hfd[a]).to_numpy()).sum()
                aborted += (e * (g.year - j).map(abort[a]).to_numpy()).sum()
            rate = weighted / py
            res["birth rate, NSFG", p, a] = 1000 * x.w.sum() / py
            res["birth rate, HFD", p, a] = rate
            for k in KINDS:
                res["births " + k, p, a] = rate * x.w[x.want == k].sum() / x.w.sum()
            unint = rate * x.w[x.want.isin(["Mistimed", "Unwanted"])].sum() / x.w.sum()
            abr = aborted / py
            res["abortion rate", p, a], res["unintended pregnancy rate", p, a] = abr, unint + abr
            res["abortion share of unintended", p, a] = 100 * abr / (unint + abr)
            y = g[g.ager.between(lo, hi)]
            tot = y.w.sum()
            sh = {s: y.w[y.status == s].sum() / tot for s in STATUS}
            res.update({("status " + s, p, a): 100 * v for s, v in sh.items()})
            couple = y.rmarital.isin([1, 2])
            trying = y.constat1 == 31
            res["in a couple", p, a] = 100 * y.w[couple].sum() / tot
            res["trying", p, a] = 100 * y.w[trying].sum() / tot
            res["trying, in a couple", p, a] = 100 * y.w[couple & trying].sum() / y.w[couple].sum()
            res["trying, not in a couple", p, a] = 100 * y.w[~couple & trying].sum() / y.w[~couple].sum()
            ever = 1 - sh[NEVER]
            active = ever - sh[RECENT]
            exposed = active - sh[PREG] - sh[STERILE]
            res["f_ever", p, a], res["f_active", p, a], res["f_exposed", p, a] = ever, active / ever, exposed / active
            for nn, nv in NONE.items():
                risk = sum(sh[k] * v for k, v in FAIL.items()) + sh[NOMETHOD] * nv
                res["risk " + nn, p, a], res["failure " + nn, p, a] = 10 * risk, risk / exposed
    for a in AGES:
        def r(m, p):
            return res[m, p, a]
        base = r("birth rate, HFD", FIRST)
        res["birth rate change", a] = 100 * (r("birth rate, HFD", LAST) / base - 1)
        for k in KINDS:
            res["part " + k, a] = 100 * (r("births " + k, LAST) - r("births " + k, FIRST)) / base
        res["part Unintended", a] = res["part Mistimed", a] + res["part Unwanted", a]
        res["unintended share of fall", a] = 100 * res["part Unintended", a] / res["birth rate change", a]
        for name, kinds in (("intended births change", ["Intended"]), ("unintended births change", ["Mistimed", "Unwanted"])):
            v = [sum(r("births " + k, q) for k in kinds) for q in (FIRST, LAST)]
            res[name, a] = 100 * (v[1] / v[0] - 1)
        u0, u1 = ((r("unintended pregnancy rate", q), 1 - r("abortion share of unintended", q) / 100)
                  for q in (FIRST, LAST))
        res["abortion change", a] = 100 * (r("abortion rate", LAST) / r("abortion rate", FIRST) - 1)
        res["unintended pregnancy change", a] = 100 * (u1[0] / u0[0] - 1)
        tot_u = 100 * (u1[0] * u1[1] / (u0[0] * u0[1]) - 1)
        lu = np.log(1 + tot_u / 100)
        res["unintended births, from pregnancies", a] = tot_u * np.log(u1[0] / u0[0]) / lu
        res["unintended births, from abortion share", a] = tot_u * np.log(u1[1] / u0[1]) / lu
        res["abortion gap", a] = 100 * (u1[0] / u0[0] - 1) - 100 * (r("risk none 40%", LAST) / r("risk none 40%", FIRST) - 1)
        c, t1, t0 = "in a couple", "trying, in a couple", "trying, not in a couple"
        cm = [(r(c, q)) / 100 for q in (FIRST, LAST)]
        gap = np.mean([r(t1, q) - r(t0, q) for q in (FIRST, LAST)])
        res["trying change", a] = r("trying", LAST) - r("trying", FIRST)
        res["trying change, fewer couples", a] = (cm[1] - cm[0]) * gap
        for nn in NONE:
            r0, r1 = r("risk " + nn, FIRST), r("risk " + nn, LAST)
            total, lr = 100 * (r1 / r0 - 1), np.log(r1 / r0)
            res["risk change " + nn, a] = total
            for lbl, key in {**FACTORS, "Method mix": "failure " + nn}.items():
                res[f"risk part {lbl} | {nn}", a] = total * np.log(r(key, LAST) / r(key, FIRST)) / lr
    return res


def checks(d):
    """Against NCHS: all births (Key Statistics "I"; its "5 years" label does not fit its figures),
    births in 5 years by age (NHSR 55, table 2) and current method (Data Brief 388)."""
    def split(x):
        return {k: round(float(100 * x.w[x.want == k].sum() / x.w.sum()), 1) for k in KINDS}
    every = births(d, 60)
    print("All births: NCHS 63.3/22.9/13.8 (2015-17), 62.0/22.4/15.7 (2017-19)")
    for wv in ("2015-2017", "2017-2019"):
        print("  ", wv, split(every[every.wave == wv]))
    b5 = births(d, 5)
    b5 = b5[b5.wave == "2006-2010"]
    print("5 years to 2006-10: NCHS 22.8/57.9/19.3 under 20; 49.9/33.6/16.5 at 20-24 (here: 5 whole calendar years)")
    for lo, hi in ((0, 19), (20, 24)):
        print("  ", lo, hi, split(b5[b5.age.between(lo, hi)]))
    print("Method 2017-19: NCHS 15-19 any 38.7 pill 19.5 condom 5.1 LARC 5.8; 20-29 pill 21.6 condom 10.4 LARC 13.7")
    g = d[d.wave == "2017-2019"]
    for lo, hi in ((15, 19), (20, 29)):
        y = g[g.ager.between(lo, hi)]
        c = y.constat1
        print("  ", lo, hi, {n: round(float(100 * y.w[f].sum() / y.w.sum()), 1) for n, f in
                             {"any": c < 30, "pill": c == 6, "condom": c == 12, "LARC": c.isin([3, 10])}.items()})


def estimate(d, hfd, abort, window, reps=REPS):
    b, ex = births(d, window), exposure(d, window)
    est = analyse(d, b, ex, hfd, abort, d.w, window)
    rng = np.random.default_rng(1)
    r = pd.DataFrame([analyse(d, b, ex, hfd, abort, bootstrap_weights(d, rng), window) for _ in range(reps)])
    return pd.DataFrame([dict(window=window, measure=k[0], period=k[1] if len(k) == 3 else f"{FIRST} to {LAST}",
                              age=k[-1], value=v, low=r[k].quantile(0.025), high=r[k].quantile(0.975))
                         for k, v in est.items()])


def plots(t, abort):
    def get(m, a, p=None):
        x = t[(t.window == WINDOW) & (t.measure == m) & (t.age == a)]
        return (x if p is None else x[x.period == p]).iloc[0]

    ages = list(AGES)
    legend = dict(orientation="h", yref="container", y=0.01, yanchor="bottom", x=0)
    style = dict(template="plotly_white", margin=dict(t=70, l=70, r=20, b=120), legend=legend)
    fig = make_subplots(1, 3, subplot_titles=ages, shared_yaxes=True)
    colors = ["#d9d9d9", "#bdbdbd", "#4c72b0", "#7f7f7f", "#1b7837", "#5aae61", "#a6dba0", "#fee08b", "#f46d43", "#a50026"]
    for s, c in zip(STATUS, colors):
        for i, a in enumerate(ages, 1):
            rounds = [*PERIODS, *WEB]
            fig.add_bar(x=[0, 1, 2, 3.6, 4.6], y=[get("status " + s, a, p).value for p in rounds], name=s, marker_color=c,
                        legendgroup=s, showlegend=i == 1, row=1, col=i, customdata=rounds, width=0.85,
                        hovertemplate="%{customdata}<br>" + s + ": %{y:.1f}%<extra></extra>")
    fig.update_xaxes(tickvals=[0, 1, 2, 3.6, 4.6], ticktext=[*PERIODS, *WEB], tickangle=-45, showgrid=False)
    for i in range(1, 4):
        fig.add_vline(x=2.8, line=dict(color="#666", width=1, dash="dash"), row=1, col=i)
        for x, t_ in ((1, "In person"), (4.1, "Web*")):
            fig.add_annotation(x=x, y=101, text=t_, showarrow=False, yanchor="bottom", font=dict(size=11, color="#666"),
                               row=1, col=i)
    fig.update_layout(barmode="stack", title="Sex and contraception at interview, US women"
                      "<br><sup>* About three-quarters of interviews by web, so not directly comparable</sup>", template="plotly_white",
                      margin=dict(t=110, r=20), legend=dict(x=1.02, y=1, traceorder="reversed"))
    fig.update_yaxes(ticksuffix="%", range=[0, 107], dtick=20)
    write_html(fig, OUT / "nsfg_sex_contraception.html")

    fig = go.Figure()
    for m, n, c in [("unintended births change", "Unintended births", "#c44e52"),
                    ("risk change none 40%", "Predicted risk (no method: 40% a year)", "#4c72b0"),
                    ("risk change none 85%", "Predicted risk (no method: 85% a year)", "#8da0cb")]:
        r = [get(m, a) for a in ages]
        fig.add_bar(x=ages, y=[x.value for x in r], name=n, marker_color=c,
                    hovertemplate=n + ": %{y:.0f}%<extra></extra>",
                    error_y=dict(type="data", symmetric=False, array=[x.high - x.value for x in r],
                                 arrayminus=[x.value - x.low for x in r], color="black", thickness=1))
    fig.update_layout(barmode="group", title="Unintended births, and the risk predicted from sex and contraception",
                      yaxis=dict(title="Change, 2006–10 to 2015–19", ticksuffix="%"), **style)
    write_html(fig, OUT / "nsfg_risk_vs_unintended.html")

    fig = make_subplots(1, 2, subplot_titles=["Abortions per 1,000 women", "Abortions per 100 births and abortions"])
    births_g = abortion_rates()[1]
    for a, c in zip(ages, ["#c44e52", "#4c72b0", "#55a868"]):
        x = [y for y in abort[a].index if y >= 2000]
        fig.add_scatter(x=x, y=abort[a][x], name=a, line_color=c, legendgroup=a, row=1, col=1,
                        hovertemplate=a + " %{x}: %{y:.1f}<extra></extra>")
        share = 100 * abort[a][x] / (abort[a][x] + births_g[a][x])
        fig.add_scatter(x=x, y=share, line_color=c, legendgroup=a, showlegend=False, row=1, col=2,
                        hovertemplate=a + " %{x}: %{y:.1f}%<extra></extra>")
    fig.update_yaxes(rangemode="tozero")
    fig.update_layout(title="US abortions by age", template="plotly_white", margin=dict(t=80, l=50, r=20, b=80), legend=legend)
    fig.update_yaxes(ticksuffix="%", row=1, col=2)
    write_html(fig, OUT / "us_abortions_by_age.html")


def main():
    d = load()
    d["status"] = status(d)
    print("no status:", int(d.status.isna().sum()))
    b = births(d, WINDOW)
    for a, (lo, hi) in AGES.items():
        print(a, "women", d[d.ager.between(lo, hi)].groupby("period").size().to_dict(),
              "births", b[b.age.between(0 if lo == 15 else lo, hi)].groupby("period").size().to_dict())
    checks(d)
    asfr = load_asfr(("USA",))
    hfd = {a: 1000 * asfr[asfr.age.between(lo, hi)].groupby("year").asfr.mean() for a, (lo, hi) in AGES.items()}
    abort, gbirth = abortion_rates()
    print("Guttmacher / HFD births per 1,000, 2003 and 2016:",
          {a: [round(float(gbirth[a][y] / hfd[a][y]), 3) for y in (2003, 2016)] for a in AGES})
    t = pd.concat([estimate(d, hfd, abort, WINDOW), estimate(d, hfd, abort, 5),
                   web_status(load_web())], ignore_index=True)
    t.to_csv(OUT / "nsfg_pregnancy_breakdown.csv", index=False, float_format="%.4g", encoding="utf-8",
             lineterminator="\n")
    plots(t, abort)
    return t


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = main()
    for (win, m), g in t.groupby(["window", "measure"], sort=False):
        print(f"\n{m} [window {win}]")
        for x in g.itertuples():
            print(f"   {x.age} {x.period}: {x.value:.2f} [{x.low:.2f}, {x.high:.2f}]")
