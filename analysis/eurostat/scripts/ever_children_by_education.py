"""Europe: share who have ever lived with children, by education, age, sex and birth year, ESS rounds 1-11.

The measure (`child` in ever_partnered.py) counts own, step-, adopted, foster and a partner's children. The estimates and
the Lexis surfaces use the same method as ever having lived with a partner (ever_partnered_by_education.py and
ever_partnered_lexis.py), including the smoothing.

Outputs: analysis/eurostat/outputs/ever_children_by_education*.csv and .html, ever_children_lexis*.csv and .html
"""

import sys

import pandas as pd

from _common import OUTDIR
from ever_partnered import load
from ever_partnered_by_education import MID, PERIODS, grid, table
from ever_partnered_lexis import draw, draw_overlay, prepare, surfaces

NAME = "ever_children_by_education"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    full = load(20, 45)
    for p, (lo, hi) in PERIODS.items():
        full.loc[full.essround.between(lo, hi), "period"] = p
    d = full[~full.enrolled].assign(child_partnered=lambda x: x.child.where(x.ever.eq(1)))
    t = table(d, ["child", "child_partnered"]).assign(mid=lambda x: x.period.map(MID))
    t.round(3).to_csv(OUTDIR / f"{NAME}.csv", index=False)
    checked = d[d.birth.notna() & d.child.notna()]
    agree = checked.assign(same=checked.birth.eq(checked.child)).groupby(["sex", "edu"]).agg(n=("same", "size"), agree=("same", "mean"), birth=("birth", "mean"), child=("child", "mean"))
    agree.round(4).to_csv(OUTDIR / f"{NAME}_births_check.csv")
    sexes, ages = ["Women", "Men"], [f"ages {b}" for b in ("20–24", "25–29", "30–34", "35–39")]
    pick = lambda o: lambda t, r, c: t[(t.kind == "share") & (t.outcome == o) & (t.sex == r) & (t.band == c.removeprefix("ages "))]
    grid(t, sexes, ages, pick("child"), "Europe: ever lived with children, by education", f"{NAME}.html")
    grid(t, sexes, ages, pick("child_partnered"), "Europe: lived with children, if ever lived with a partner", f"{NAME}_partnered.html")

    partner = surfaces(prepare(full[full.agea.le(44)]).reset_index(drop=True))
    child = surfaces(prepare(full[full.agea.le(44)].assign(ever=full.child)).reset_index(drop=True))
    child.round(2).to_csv(OUTDIR / "ever_children_lexis.csv", index=False)
    tens = range(10, 100, 10)
    draw(child, "Europe: ever lived with children, by birth year, age and education", "ever_children_lexis.html", levels=tens)
    draw(partner, "Europe: ever lived with a partner (colour) and with children (lines)", "ever_children_lexis_partner.html", lines=child,
         levels=tens, noun=("Partner", "Children"))
    draw_overlay(child, "Europe: ever lived with children, upper secondary (colour) and tertiary (lines)", "ever_children_lexis_overlay.html")


if __name__ == "__main__":
    main()
