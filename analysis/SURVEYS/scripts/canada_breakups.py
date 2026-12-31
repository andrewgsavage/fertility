"""Canada: what people aged 30-34 had done by age 30: had a child, or were childless and with a first partner, separated or never
partnered. Also who has a partner living elsewhere, and how soon mothers have a second child.

General Social Survey (Family) public-use files, 2001, 2006, 2011 and 2017. Unions are marriages and common-law, dated from moving
in, and end at the separation or the partner's death. The 2001 births are in a separate child file, joined on RECID. The surveys
have too many mothers, so women are reweighted to the registers' share of mothers by 30 for the same birth years (Human Fertility
Database), which keeps the survey's split among childless women. Men can't be. Partners living elsewhere leave out 2006, which
skipped people who had ever lived common-law. Intervals allow for weights but not the rest of the design.

Inputs: data_dir("statcan")/gss<year>/x (see canada_family_histories.py); HFD ccfrVHbo.txt
Outputs: research/data/survey_canada_{breakups,living_apart,second_births}.csv, analysis/SURVEYS/outputs/canada_breakups.html
"""

import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from canada_family_histories import FILES, mothers
from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

STATUS = {"child": ("Had a child", "#eb6834"), "first": ("No child, still with first partner", "#2a78d6"),
          "later": ("No child, with a later partner", "#1baf7a"), "separated": ("No child, separated", "#9b59b6"),
          "never": ("No child, never lived with a partner", "#7f7f7f")}
OUT = REPO / "research" / "data"


def fixed(data, layout, want):
    pos = {}
    for line in open(layout, encoding="latin-1"):
        m = re.match(r"^\s*/?\s*(\w+)\s+(\d+)\s*-\s*(\d+)", line)
        if m:
            pos.setdefault(m[1], (int(m[2]) - 1, int(m[3])))
    cols = sorted((c for c in pos if re.fullmatch(want, c)), key=pos.get)
    d = pd.read_fwf(data, colspecs=[pos[c] for c in cols], names=cols, header=None, encoding="latin-1", dtype=str)
    return d.apply(pd.to_numeric, errors="coerce")


def load(year):
    src = data_dir("statcan") / f"gss{year}" / "x"
    want = (r"RECID|WGHT_PER|SEX|AGEC|MARSTAT|TOTALCHDC|TOTCHDC|CUE_Q120|LAT_Q?120|AGE_(CL_)?(MA|CU)\dC?|AGE_(SEP|DTH)_(MA|CU)\dC?|AGE_MARR\dC?|AGECLPR_MARR\d"
            r"|AGE_(SEP|DTH)_(MARR|CL)\dC?|CURR(MARR|CL)_(MARR|CL)\d|AGE_CL\dC?|AGE_CHDBORN_\dC?|A(GE|CL|SEP|DTH)MA\dC|A(SEP|DTH)?CU\dC|ACHB\dC")
    if year == 2017:
        f = src / "GSS31PUMF_en.dta"
        with pd.read_stata(f, iterator=True) as r:
            cols = [c for c in r.variable_labels() if re.fullmatch(want, c)]
        d = pd.read_stata(f, columns=cols, convert_categoricals=False)
    else:
        d = fixed(src / FILES[year][0], src / FILES[year][1], want)

    def ages(*patterns):
        c = [c for c in d if any(re.fullmatch(p, c) for p in patterns)]
        return d[c].where((d[c] > 10) & (d[c] < 99)).min(axis=1)  # 2017 gives the third separation as a code, not an age

    unions = []  # start, end, whether it is the current one
    for k in range(5):
        for start, end in (((f"AGE_(CL_)?MA{k}C?", f"AGE_MARR{k}C?", f"AGECLPR_MARR{k}", f"A(GE|CL)MA{k}C"),
                            (f"AGE_(SEP|DTH)_MA{k}C?", f"AGE_(SEP|DTH)_MARR{k}C?", f"A(SEP|DTH)MA{k}C")),
                           ((f"AGE_CU{k}C?", f"AGE_CL{k}C?", f"ACU{k}C"), (f"AGE_(SEP|DTH)_CU{k}C?", f"AGE_(SEP|DTH)_CL{k}C?", f"A(SEP|DTH)CU{k}C"))):
            begin = ages(*start)
            for c in (f"CURRMARR_MARR{k}", f"CURRCL_CL{k}"):  # 2001 repeats the current union among the numbered ones
                if c in d and ("MARR" in c) == ("MA" in start[0]):
                    begin = begin.mask(d[c] == 1)
            unions.append((begin, ages(*end), k == 0))
    if year == 2001:
        c = fixed(src / "C15PUMFC.DAT", src / "C15PUMFC_CARDS_E.sps", "RECID|CHDTYPE|AGE_CHDBORN")
        c = c[(c.CHDTYPE == 1) & (c.AGE_CHDBORN < 99)].sort_values(["RECID", "AGE_CHDBORN"])
        c = c.assign(k=c.groupby("RECID").cumcount()).pivot(index="RECID", columns="k", values="AGE_CHDBORN")
        kids = c.reindex(d.RECID).reset_index(drop=True)
    else:
        kids = d[[c for c in d if re.match("AGE_CHDBORN|ACHB", c)]]
    kids = pd.DataFrame(np.sort(kids.where(kids < 99).to_numpy(), axis=1))
    out = pd.DataFrame({"year": year, "sex": d.SEX, "age": d.AGEC, "born": year - d.AGEC, "w": d.WGHT_PER / d.WGHT_PER.mean(),
                        "couple": d.MARSTAT.isin([1, 2]), "child": kids[0].fillna(999), "second": kids[1].fillna(999)})
    lat = [c for c in d if re.fullmatch(r"CUE_Q120|LAT_Q?120", c)]
    out["apart"] = d[lat[0]] if lat else np.nan
    by = 30
    started = pd.concat([s < by for s, _, _ in unions], axis=1).any(axis=1)
    ended = pd.concat([e < by for _, e, _ in unions], axis=1).any(axis=1)
    within = pd.concat([(s < by) & ~(e < by) for s, e, _ in unions], axis=1).any(axis=1)
    out["status"] = np.select([out.child < by, ~started, within & ~ended, within & ended], ["child", "never", "first", "later"], "separated")
    children = d["TOTCHDC" if year == 2017 else "TOTALCHDC"]
    no_end = pd.concat([(s < by) & e.isna() for s, e, now in unions if not now], axis=1).any(axis=1)
    out["known"] = ~((out.child == 999) & (children > 0)) & ~no_end
    q = out.age.between(30, 34)
    print(year, "aged 30-34:", q.sum(), "left out for an unknown date:", (q & ~out.known).sum())
    return out


def share(y, w):
    p = (y * w).sum() / w.sum()
    return round(100 * p, 1), round(100 * ((w * (y - p)) ** 2).sum() ** 0.5 / w.sum(), 2)


def main():
    d, reg = pd.concat([load(y) for y in (2001, 2006, 2011, 2017)]), mothers()
    rows, apart, second = [], [], []
    for (year, sex), g in d.groupby(["year", "sex"]):
        who = "female" if sex == 2 else "male"
        q = g[g.age.between(30, 34) & g.known]
        w, m = q.w, None
        if sex == 2:
            m, s = np.average([reg[b, 30] for b in q.born], weights=q.w), share(q.child < 30, q.w)[0] / 100
            w = q.w * np.where(q.child < 30, m / s, (1 - m) / (1 - s))
        for k in STATUS:
            v, se = share(q.status == k, w)
            rows.append(dict(survey="GSS Family", country="CAN", year=year, sex=who, age_low=30, age_high=34, by_age=30, status=k, value=v, se=se,
                             before_reweighting=share(q.status == k, q.w)[0], n=len(q)))
        if year != 2006:
            for lo, hi in ((20, 24), (25, 34), (25, 29), (30, 34), (35, 39)):
                q = g[g.age.between(lo, hi) & (g.couple | g.apart.isin([1, 2]))]
                for k, y in (("living together", q.couple), ("partner elsewhere", ~q.couple & (q.apart == 1)), ("no partner", ~q.couple & (q.apart == 2))):
                    v, se = share(y, q.w)
                    apart.append(dict(survey="GSS Family", country="CAN", year=year, sex=who, age_low=lo, age_high=hi, status=k, value=v, se=se, n=len(q)))
        if sex == 2:
            when = g.born + 0.5 + g.child
            for a, b in ((-9, -5), (-14, -10)):
                q = g[(when >= year + a) & (when < year + b + 1) & (g.child < 45)]
                v, se = share(q.second - q.child <= 4, q.w)
                second.append(dict(survey="GSS Family", country="CAN", year=year, first_births=f"{year + a}-{year + b}", measure="second child within 4 years", value=v, se=se, n=len(q)))
    t, apart, second = pd.DataFrame(rows), pd.DataFrame(apart), pd.DataFrame(second)
    for name, x in (("breakups", t), ("living_apart", apart), ("second_births", second)):
        x.to_csv(OUT / f"survey_canada_{name}.csv", index=False, lineterminator="\n")

    fig = make_subplots(1, 2, shared_yaxes=True, horizontal_spacing=0.05, subplot_titles=["Women", "Men"])
    for (sex, k), g in t.groupby(["sex", "status"], sort=False):
        name, color = STATUS[k]
        fig.add_trace(go.Scatter(x=g.year, y=g.value, name=name, legendgroup=k, showlegend=sex == "female", mode="lines+markers",
                                 line=dict(color=color, width=2.5), marker=dict(size=7),
                                 error_y=dict(type="data", array=1.96 * g.se, width=0, thickness=1),
                                 hovertemplate=name + ", %{x}: %{y:.0f}%<extra></extra>"), 1, 1 if sex == "female" else 2)
    fig.update_xaxes(range=[1999.5, 2018.5], tickvals=[2001, 2006, 2011, 2017])
    fig.update_yaxes(range=[0, 60], dtick=10, ticksuffix="%")
    fig.update_layout(template="plotly_white", title="Canada: situation at age 30", hovermode="closest", margin=dict(t=80, b=110, l=50, r=20),
                      legend=dict(orientation="h", x=0, y=-0.1, yanchor="top"))
    write_html(fig, outputs_dir("SURVEYS") / "canada_breakups.html")

    pd.set_option("display.width", 200)
    print(t.assign(v=t.value.astype(str) + "±" + (1.96 * t.se).round(1).astype(str)).pivot(index=["sex", "status"], columns="year", values="v").to_string())
    print(t.pivot_table(index=["sex", "status"], columns="year", values="before_reweighting").to_string(), t.groupby(["sex", "year"]).n.first().to_string())
    print(apart.assign(v=apart.value.astype(str) + "±" + (1.96 * apart.se).round(1).astype(str)).pivot(index=["sex", "age_low", "age_high", "status"], columns="year", values="v").to_string())
    print(second.to_string())


if __name__ == "__main__":
    main()
