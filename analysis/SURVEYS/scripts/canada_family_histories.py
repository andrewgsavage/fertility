"""Canada: share of women and men aged 30-34 who had left home and moved in with a partner by 25 and 30, by survey year.

General Social Survey (Family) public-use files, 2001, 2006, 2011 and 2017 (cycles 15, 20, 25, 31), retrospective histories.
"Age first left home", "first marriage" and "first common-law union" are blank in the files when the first is also the last or the
current one, so each event is the earliest of all the ages given for it. A union is a marriage or living common-law.

Rounds are compared at the same age at interview, not pooled by birth year: the same birth years report leaving home much less
when interviewed in their early 20s (men born 1985-89, left by 25: 52% in 2011, 71% in 2017), so the youngest would seem to fall.
The surveys have too many mothers (59% by 30 in 2011, 45% in the birth registers), so mothers come from the Human Fertility
Database for the same birth years, and a second estimate reweights the women to the registers' share of mothers.
Intervals allow for weights but not the rest of the design.

Inputs: data_dir("statcan")/gss<year>/x, from the zips at https://www150.statcan.gc.ca/n1/pub/45-25-0001/index-eng.htm; HFD ccfrVHbo.txt
Outputs: research/data/survey_canada_family_histories.csv, analysis/SURVEYS/outputs/canada_family_histories.html; prints the docs table.
"""

import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

FILES = {2001: ("C15PUMFM.DAT", "C15PUMFM_CARDS_E.sps"), 2006: ("C20PUMFM.DAT", "C20Pumfm_SPSS_CARDS_E.sps"), 2011: ("C25PUMF.DAT", "SPSS_E.SPS")}
# column patterns by event: ages (years, blank codes 99.3 and over, or 999), then the count that is 0 if it never happened
EVENTS = {
    2001: dict(home=(r"AGE_LFTHOM(F|LC)", "NO_LFTHOMC"), union=(r"AGE_MA0C|AGE_CL_MA0|AGE_MARR\dC?|AGECLPR_MARR\d|AGE_CU0C|AGE_CL\dC?", None)),
    2006: dict(home=(r"AGE_LFTHOM(F|LC)", "NO_LFTHOMC"), union=(r"AGE_(CL_)?MA\dC?|AGE_CU\dC?", None), child=(r"AGE_CHDBORN_\d", "TOTALCHDC")),
    2011: dict(home=(r"AGE_LFTHOM[FL]C", "NO_LFTHOMC"), union=(r"AGE_(CL_)?MA\dC|AGE_CU\dC", None), child=(r"AGE_CHDBORN_\dC", "TOTALCHDC")),
    2017: dict(home=(r"ALHOMFC|ALFHOMLC", "NLFTHOMC"), union=(r"AGEMA\dC|ACLMA\dC|ACU\dC", None), child=(r"ACHB\dC", "TOTCHDC")),
}
LINES = {"home": ("Left home", "#7f7f7f"), "union": ("Moved in with a partner", "#2a78d6"), "mother": ("Had a child (registers)", "#eb6834")}


def load(year):
    src = data_dir("statcan") / f"gss{year}" / "x"
    ev = EVENTS[year]
    pat = "|".join(p for p, _ in ev.values())
    base = ["WGHT_PER", "AGEC", "SEX", "BRTHCAN", *[c for _, c in ev.values() if c]]
    if year == 2017:
        f = src / "GSS31PUMF_en.dta"
        with pd.read_stata(f, iterator=True) as r:
            names = list(r.variable_labels())
        cols = [c for c in names if c in base or re.fullmatch(pat, c)]
        d = pd.read_stata(f, columns=cols, convert_categoricals=False)
    else:
        pos = {}
        for line in open(src / FILES[year][1], encoding="latin-1"):
            m = re.match(r"^\s*/?\s*(\w+)\s+(\d+)\s*-\s*(\d+)", line)
            if m:
                pos.setdefault(m[1], (int(m[2]) - 1, int(m[3])))
        cols = sorted((c for c in pos if c in base or re.fullmatch(pat, c)), key=pos.get)
        d = pd.read_fwf(src / FILES[year][0], colspecs=[pos[c] for c in cols], names=cols, header=None, encoding="latin-1", dtype=str)
        d = d.apply(pd.to_numeric, errors="coerce")
    out = pd.DataFrame({"round": year, "sex": d.SEX, "age": d.AGEC, "born": year - d.AGEC, "w": d.WGHT_PER / d.WGHT_PER.mean(),
                        "native": d[base[3]]})
    for name, (p, count) in ev.items():
        ages = d[[c for c in cols if re.fullmatch(p, c)]]
        print(year, name, list(ages.columns))
        known = ages.where(ages < 99)
        first = known.min(axis=1)
        unknown = first.isna() & ((ages.round(1).isin([99.3, 99.5, 99.8, 99.9]) | (ages > 999.75) | (ages.round(1) == 99.7) & (year == 2017)).any(axis=1))
        if count:
            unknown |= first.isna() & (d[count] > 0)
        out[name] = first.fillna(999).mask(unknown)
    return out


def share(d, event, by, w):
    """Weighted % for whom `event` came before age `by`, and its standard error."""
    y = d[event] < by
    p = (y * w).sum() / w.sum()
    return 100 * p, 100 * ((w * (y - p)) ** 2).sum() ** 0.5 / w.sum()


def mothers():
    """First births per woman before each exact age, by birth year (HFD rows are completed ages)."""
    h = read_hfd("ccfrVHbo.txt", ["code", "cohort", "age", "all", "c1", "c2", "c3", "c4", "c5"])
    h = h[h.code == "CAN"]
    return h.set_index(["cohort", age_to_int(h.age) + 1]).c1


def main():
    reg, rows = mothers(), []
    for year in EVENTS:
        d = load(year)
        d = d[d.age.between(30, 34) & d.home.notna() & d.union.notna()]
        for sex, code in (("female", 2), ("male", 1)):
            g = d[d.sex == code]
            for by in (25, 30):
                new = lambda event, value, se=None, adj=None: rows.append(dict(
                    survey="GSS Family", country="CAN", year=year, sex=sex, age_low=30, age_high=34, event=event, by_age=by,
                    value=round(value, 1), se=se and round(se, 2), reweighted=adj and round(adj, 1), n=len(g)))
                m = np.average([reg[b, by] for b in g.born], weights=g.w) if sex == "female" else None
                w = None
                if m and year > 2001:  # weights that give the registers' share of mothers
                    q = g[g.child.notna()]
                    s = share(q, "child", by, q.w)[0] / 100
                    w = q.w * np.where(q.child < by, m / s, (1 - m) / (1 - s))
                    print(year, by, f"mothers: survey {100 * s:.1f}, registers {100 * m:.1f}")
                for e in ("home", "union"):
                    new(e, *share(g, e, by, g.w), adj=share(q, e, by, w)[0] if w is not None else None)
                if m:
                    new("mother", 100 * m)
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_canada_family_histories.csv", index=False, lineterminator="\n")

    fig = make_subplots(2, 2, shared_yaxes=True, horizontal_spacing=0.05, vertical_spacing=0.13,
                        subplot_titles=["Women, by age 25", "Women, by age 30", "Men, by age 25", "Men, by age 30"])
    for (sex, by, e), g in t.groupby(["sex", "by_age", "event"], sort=False):
        name, color = LINES[e]
        fig.add_trace(go.Scatter(
            x=g.year, y=g.value, name=name, legendgroup=e, showlegend=bool(sex == "female" and by == 25), mode="lines+markers",
            line=dict(color=color, width=2.5), marker=dict(size=7),
            error_y=None if e == "mother" else dict(type="data", array=1.96 * g.se.astype(float), width=0, thickness=1),
            hovertemplate=f"{name} by {by}, " + "%{x}: %{y:.0f}%<extra></extra>"), 1 if sex == "female" else 2, 1 if by == 25 else 2)
    fig.update_xaxes(range=[1999.5, 2018.5], tickvals=list(EVENTS))
    fig.update_yaxes(range=[0, 100], dtick=20, ticksuffix="%")
    fig.update_layout(template="plotly_white", title="Canada: left home, first partner and first child,<br>people aged 30–34",
                      hovermode="closest", margin=dict(t=110, b=80, l=50, r=20),
                      legend=dict(orientation="h", x=0, y=-0.06, yanchor="top"))
    write_html(fig, outputs_dir("SURVEYS") / "canada_family_histories.html")

    print("| Aged 30–34 | Survey | Left home by 25 | Left home by 30 | Partner by 25 | Partner by 30 | Child by 25 | Child by 30 |\n"
          "|---|---|--:|--:|--:|--:|--:|--:|")
    v = t.set_index(["sex", "year", "event", "by_age"])
    for sex in ("female", "male"):
        for y in EVENTS:
            cells = [f"{v.value[sex, y, e, b]:.0f}" if (sex, y, e, b) in v.index else "–" for e in LINES for b in (25, 30)]
            print(f"| {'Women' if sex == 'female' else 'Men'} | {y} | " + " | ".join(cells) + " |")
    print(t[t.event == "union"].to_string())


if __name__ == "__main__":
    main()
