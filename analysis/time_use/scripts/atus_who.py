"""Time with friends, with a resident partner and alone, by age and sex, from American Time Use
Survey microdata. Put the multi-year zips (atusresp, atusrost, atusact, atuswho) in data/ATUS by hand:
bls.gov refuses scripts. Paid work and classes are left out, because
who was there was only asked from 2010 for work and until 2005 for classes.

By birth year (diary year minus age), a point covers only people born in years that the survey followed through every
age of the band, 3 birth years pooled, so that the age mix is the same along each line.

Outputs: atus_who_by_year.csv, atus_who_by_period.csv, atus_who_by_birth_year.csv, atus_who_by_age.html,
atus_who_by_age_log.html, atus_friends_by_sex.html, atus_friends_by_partner.html, atus_who_by_birth_year.html,
atus_friends_by_partner_birth.html. Without the zips, only the charts are redrawn, from the csv files.
"""

import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plotting import write_html, y_limits_switch
from common.smooth import trend_traces

RAW = data_dir("ATUS")
OUT = outputs_dir("time_use")
AGES = {"15–19": (15, 19), "20–24": (20, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
WHO = {"friends": [54], "partner": [20, 21], "alone": [18, 19]}
PERIODS = {"2003–06": (2003, 2006), "2007–10": (2007, 2010), "2011–14": (2011, 2014), "2015–19": (2015, 2019),
           "2021–22": (2021, 2022), "2023–25": (2023, 2025)}
MARK = 2012  # calendar year marked on the lines by birth year
YEARS = (2003, 2025)
MIN_N = 100  # smallest group shown
COLORS = dict(zip(AGES, ["#ff7f0e", "#d62728", "#7b3294", "#1f77b4", "#222222"], strict=True))


def read(name, cols):
    path = max(RAW.glob(f"atus{name}-*.zip"))
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if n.endswith(".dat"))
        with z.open(member) as f:
            return pd.read_csv(f, usecols=cols)


def people():
    """One row per respondent aged 15-39, with minutes a day by who was there."""
    r = read("resp", ["TUCASEID", "TUYEAR", "TUFNWGTP"])
    roster = read("rost", ["TUCASEID", "TULINENO", "TERRP", "TEAGE", "TESEX"])
    me = roster[roster.TULINENO == 1].set_index("TUCASEID")
    r = r.join(me[["TEAGE", "TESEX"]], on="TUCASEID")
    r["couple"] = r.TUCASEID.isin(roster[roster.TERRP.isin([20, 21])].TUCASEID)
    r = r[r.TEAGE.between(15, 39)].copy()
    act = read("act", ["TUCASEID", "TUACTIVITY_N", "TUACTDUR24", "TRTIER1P", "TRTIER2P"])
    act = act[act.TUCASEID.isin(r.TUCASEID)]
    who = read("who", ["TUCASEID", "TUACTIVITY_N", "TUWHO_CODE"])
    who = who[who.TUCASEID.isin(r.TUCASEID)]
    key = ["TUCASEID", "TUACTIVITY_N"]
    for name, codes in WHO.items():
        flag = who[who.TUWHO_CODE.isin(codes)][key].drop_duplicates().assign(**{name: True})
        act = act.merge(flag, on=key, how="left")
        act[name] = act[name].eq(True)
    free = act[(act.TRTIER1P != 5) & (act.TRTIER2P != 601)]
    for name in WHO:
        r[name] = r.TUCASEID.map(free[free[name]].groupby("TUCASEID").TUACTDUR24.sum()).fillna(0)
    r["saw_friends"] = 100.0 * (r.friends > 0)
    r["age"] = ""
    for label, (lo, hi) in AGES.items():
        r.loc[r.TEAGE.between(lo, hi), "age"] = label
    return r


def summary(d, by, measures):
    """Weighted mean, standard error (ignoring the survey design) and respondents for each group."""
    rows = []
    for k, g in d.groupby(by, observed=True):
        w = g.TUFNWGTP / g.TUFNWGTP.sum()
        for m in measures:
            mean = (w * g[m]).sum()
            rows.append((*k, m, mean, np.sqrt((w**2 * (g[m] - mean) ** 2).sum()), len(g)))
    return pd.DataFrame(rows, columns=[*by, "measure", "value", "se", "n"]).round(2)


def tables():
    r = people()
    r = r[r.TUYEAR != 2020]  # no interviews from mid-March to early May
    measures = [*WHO, "saw_friends"]
    everyone = pd.concat([r.assign(sex="All"), r.assign(sex=r.TESEX.map({1: "Men", 2: "Women"}))])
    groups = pd.concat([everyone.assign(living="All"),
                        everyone.assign(living=np.where(everyone.couple, "With a partner", "Without a partner"))])
    for p, (lo, hi) in PERIODS.items():
        groups.loc[groups.TUYEAR.between(lo, hi), "period"] = p
    for col, name in (("TUYEAR", "year"), ("period", "period")):
        d = summary(groups, ["sex", "living", "age", col], measures)
        d[d.n >= MIN_N].to_csv(OUT / f"atus_who_by_{name}.csv", index=False)
    cohorts = groups[groups.sex == "All"].reset_index(drop=True)
    cohorts["birth"] = cohorts.TUYEAR - cohorts.TEAGE
    lo, hi = (cohorts.age.map({a: b[i] for a, b in AGES.items()}) for i in (0, 1))
    cohorts = cohorts[(cohorts.birth + lo >= YEARS[0]) & (cohorts.birth + hi <= YEARS[1])]
    pooled = pd.concat([cohorts.assign(born=cohorts.birth + k) for k in (-1, 0, 1)])
    full = cohorts.groupby("age").birth.agg(["min", "max"])
    pooled = pooled[pooled.born.between(pooled.age.map(full["min"]), pooled.age.map(full["max"]))]
    d = summary(pooled, ["sex", "living", "age", "born"], measures)
    d[d.n >= MIN_N].to_csv(OUT / "atus_who_by_birth_year.csv", index=False)


def style(fig, title, height):
    fig.update_layout(title=title, template="plotly_white", height=height, legend=dict(orientation="h", y=-0.12),
                      margin=dict(l=60, r=20, t=90, b=60))
    fig.update_xaxes(gridcolor="#eeeeee", range=[2002, 2026], dtick=5, tick0=2005, showticklabels=True)
    fig.update_yaxes(gridcolor="#e5e5e5", rangemode="tozero")


def by_age(log=False):
    """Log: panels share one span of log units, and partners at 15–19 are left out because they are close to zero."""
    d = pd.read_csv(OUT / "atus_who_by_year.csv")
    d = d[(d.sex == "All") & (d.living == "All")]
    names = {"friends": "With friends", "partner": "With a partner they live with", "alone": "Alone"}
    fig = make_subplots(1, 3, subplot_titles=list(names.values()), horizontal_spacing=0.06)
    ranges = []
    for col, m in enumerate(names, 1):
        shown = []
        for age in AGES:
            if log and m == "partner" and age == "15–19":
                continue
            v = d[(d.measure == m) & (d.age == age)]
            shown += v.value.tolist()
            fig.add_traces(trend_traces(v.TUYEAR, v.value, name=age, color=COLORS[age], showlegend=col == 1,
                                        hovertemplate="%{y:.0f}", log=log), rows=1, cols=col)
        ranges.append(np.log10([min(shown), max(shown)]))
    style(fig, "United States: who people spend time with, by age" + (" (log scale)" if log else ""), 520)
    if log:
        half = max(hi - lo for lo, hi in ranges) / 2 + 0.03
        for col, (lo, hi) in enumerate(ranges, 1):
            mid = (lo + hi) / 2
            fig.update_yaxes(type="log", range=[mid - half, mid + half], tick0=1, dtick=np.log10(2), col=col)
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(title_text="Minutes a day", col=1)
    write_html(fig, OUT / f"atus_who_by_age{'_log' if log else ''}.html")


def friends_split(split, colors, ages, title, filename, height):
    """Minutes a day with friends by period, a panel per age and a line per value of split, with 95% intervals."""
    d = pd.read_csv(OUT / "atus_who_by_period.csv")
    d = d[(d.measure == "friends") & (d["living" if split == "sex" else "sex"] == "All")]
    cols = 3 if len(ages) > 4 else 2
    rows = -(-len(ages) // cols)
    fig = make_subplots(rows, cols, subplot_titles=ages, horizontal_spacing=0.05, vertical_spacing=0.14)
    for i, age in enumerate(ages):
        for name, color in colors.items():
            v = d[(d.age == age) & (d[split] == name)]
            fig.add_trace(go.Scatter(x=v.period.map(lambda p: sum(PERIODS[p]) / 2), y=v.value.round(0), customdata=v.period,
                                     error_y=dict(array=(1.96 * v.se).round(1), thickness=1.2, width=3), name=name,
                                     legendgroup=name, showlegend=i == 0, mode="lines+markers", marker=dict(size=6),
                                     line=dict(color=color, width=2.2), hovertemplate="%{customdata}: %{y} minutes"),
                          i // cols + 1, i % cols + 1)
    style(fig, title, height)
    fig.update_yaxes(title_text="Minutes a day", col=1)
    fig.update_layout(margin=dict(t=125), title_y=0.96)
    y_limits_switch(fig, y=1.06)
    write_html(fig, OUT / filename)


def by_birth_year(panels, ages, title, filename):
    """A panel per (heading, living, measure), a line per age band against birth year, marked where it passes MARK."""
    d = pd.read_csv(OUT / "atus_who_by_birth_year.csv")
    fig = make_subplots(1, len(panels), subplot_titles=[p[0] for p in panels], horizontal_spacing=0.06,
                        shared_yaxes=len({p[2] for p in panels}) == 1)
    for col, (_, living, measure) in enumerate(panels, 1):
        for age in ages:
            v = d[(d.living == living) & (d.measure == measure) & (d.age == age)].sort_values("born")
            lo, hi = AGES[age]
            fig.add_trace(go.Scatter(
                x=v.born, y=v.value.round(0), name=age, legendgroup=age, showlegend=col == 1, mode="lines",
                line=dict(color=COLORS[age], width=2.2), customdata=np.stack([v.born + lo, v.born + hi], axis=1),
                hovertemplate=f"Born %{{x}}, aged {age} in %{{customdata[0]}}–%{{customdata[1]}}: %{{y}} minutes"
                              "<extra></extra>"), 1, col)
            at = v[v.born == MARK - (lo + hi) // 2]
            fig.add_trace(go.Scatter(x=at.born, y=at.value.round(0), mode="markers", name=f"in {MARK}",
                                     showlegend=col == 1 and age == ages[-1], hoverinfo="skip",
                                     marker=dict(size=9, color="white", line=dict(color="#333", width=2))), 1, col)
    style(fig, title, 520)
    fig.update_xaxes(range=[1967, 2007], dtick=10, tick0=1970, title_text="Birth year")
    fig.update_layout(hovermode="closest", legend=dict(y=-0.2, itemclick=False, itemdoubleclick=False),
                      margin=dict(b=90))
    fig.update_yaxes(title_text="Minutes a day", col=1)
    write_html(fig, OUT / filename)


def main():
    if list(RAW.glob("atusresp-*.zip")):
        tables()
    by_age()
    by_age(log=True)
    friends_split("sex", {"Men": "#1f77b4", "Women": "#d62728"}, list(AGES), "United States: time with friends, by sex and age",
                  "atus_friends_by_sex.html", 680)
    friends_split("living", {"Without a partner": "#d62728", "With a partner": "#1f77b4"}, list(AGES)[1:],
                  "United States: time with friends, by whether people live with a partner", "atus_friends_by_partner.html", 680)
    by_birth_year([("With friends", "All", "friends"), ("With a partner they live with", "All", "partner"),
                   ("Alone", "All", "alone")], list(AGES),
                  "United States: who people spend time with, by birth year", "atus_who_by_birth_year.html")
    by_birth_year([("Without a partner", "Without a partner", "friends"), ("With a partner", "With a partner", "friends")],
                  list(AGES)[1:], "United States: time with friends, by birth year and partner",
                  "atus_friends_by_partner_birth.html")


if __name__ == "__main__":
    main()
