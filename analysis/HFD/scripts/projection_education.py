"""Does the recent rise in women's education help predict where the five-year trend model goes wrong?

For each jump-off year: the change over the last 5 years in the share of women aged 25-34 with tertiary education (Eurostat edat_lfse_03), known
by then, against the trend model's error 5 years later (projected minus actual) in TFR and in the birth rate at 20-29. Three corrections,
each fitted without the country it is tested on: none, the other countries' average error, and a line on the education change.
"real time" also leaves out errors not yet observable at the jump-off. Breaks: with and without spans holding a break in Eurostat's series.

Output: analysis/HFD/outputs/projection_education.csv
Run: pixi run python analysis/HFD/scripts/projection_education.py
"""

import numpy as np
import pandas as pd

from common.paths import data_dir, outputs_dir
from common.projections import Context, load_countries, observed_outcomes, run

OUT = outputs_dir("HFD") / "projection_education.csv"
GEO = {"AT": "AUT", "BE": "BEL", "BG": "BGR", "CH": "CHE", "CZ": "CZE", "DE": "DEUTNP", "DK": "DNK", "EE": "EST", "ES": "ESP", "FI": "FIN", "FR": "FRATNP",
       "HR": "HRV", "HU": "HUN", "IE": "IRL", "IS": "ISL", "IT": "ITA", "LT": "LTU", "NL": "NLD", "NO": "NOR", "PL": "POL", "PT": "PRT", "SE": "SWE",
       "SI": "SVN", "SK": "SVK", "UK": "GBRTENW"}
LEAD = SPAN = 5


def education():
    d = pd.read_csv(data_dir("eurostat") / "edat_lfse_03.csv")
    d = d[(d.sex == "F") & (d.age == "Y25-34") & (d.isced11 == "ED5-8") & d.geo.isin(GEO)]
    d = d.assign(code=d.geo.map(GEO), broken=d.OBS_FLAG.fillna("").str.contains("b").astype(float))
    share = d.pivot(index="TIME_PERIOD", columns="code", values="OBS_VALUE")
    share = share.reindex(range(share.index.min(), share.index.max() + 1))
    broken = d.pivot(index="TIME_PERIOD", columns="code", values="broken").reindex(share.index).fillna(0)
    change = (share - share.shift(SPAN)).stack().rename("change")
    breaks = broken.rolling(SPAN).sum().stack().rename("breaks")
    return pd.concat([change, breaks], axis=1).dropna().rename_axis(["jump", "code"]).reset_index()


def errors(jumps):
    countries = {c: v for c, v in load_countries(uk="GBRTENW").items() if c in GEO.values()}
    d = []
    for jump in jumps:
        past = Context(countries, jump)
        d += [run(past, c, kinds=("all",), horizon=LEAD, methods=["trend"]) for c in countries]
    d = pd.concat([f for f in d if len(f)])
    d = d[(d.method == "trend") & (d.lead == LEAD) & d.outcome.isin(["tfr", "rate_20_24", "rate_25_29"])]
    d = d.merge(pd.concat([observed_outcomes(c) for c in countries.values()]), on=["code", "outcome", "year"])
    e = (d.value - d.actual).set_axis(pd.MultiIndex.from_frame(d[["code", "jump", "outcome"]])).unstack()
    return pd.DataFrame({"tfr": e.tfr, "rate_20_29": (e.rate_20_24 + e.rate_25_29) / 2}).reset_index()


def out_of_sample(d, real_time):
    """Error left in each country-year after each correction, and the slope used."""
    rows = []
    for r in d.itertuples():
        fit = d[(d.code != r.code) & ((d.jump + LEAD <= r.jump) if real_time else True)]
        if fit.code.nunique() < 5 or fit.jump.nunique() < 3:
            continue
        b, a = np.polyfit(fit.change, fit.e, 1)
        rows.append({"code": r.code, "jump": r.jump, "none": r.e, "average": r.e - fit.e.mean(), "education": r.e - a - b * r.change, "slope": b})
    return pd.DataFrame(rows)


def block_interval(x, draws=4000, length=5):
    """95% interval of the mean over years, resampling runs of `length` years with all their countries."""
    y = x.groupby("jump").d.mean().to_numpy()
    starts = np.random.default_rng(0).integers(0, len(y), (draws, -(-len(y) // length)))
    index = ((starts[:, :, None] + np.arange(length)) % len(y)).reshape(draws, -1)[:, : len(y)]
    return np.quantile(y[index].mean(axis=1), [0.025, 0.975])


def main():
    edu = education()
    d = edu.merge(errors(sorted(edu.jump.unique())), on=["code", "jump"])
    rows = []
    for breaks, s in {"all": d, "without breaks": d[d.breaks == 0]}.items():
        for outcome in ("tfr", "rate_20_29"):
            for real_time in (False, True):
                o = out_of_sample(s.assign(e=s[outcome]), real_time)
                gain = o.assign(d=o.education.abs() - o.average.abs())
                lo, hi = block_interval(gain)
                by_country = gain.groupby("code").d.mean()
                row = {"series": breaks, "outcome": outcome, "fit": "real time" if real_time else "other countries, all years", "countries": o.code.nunique(),
                       "years": o.jump.nunique(), "first_jump": o.jump.min(), "last_jump": o.jump.max(), "cells": len(o)}
                for c in ("none", "average", "education"):
                    row |= {f"mae_{c}": o[c].abs().mean(), f"rmse_{c}": np.sqrt((o[c] ** 2).mean())}
                row |= {"education_minus_average_mae": gain.d.mean(), "lo95": lo, "hi95": hi, "countries_improved": (by_country < 0).sum(),
                        "slope_per_10_points": 10 * o.slope.mean(), "correlation": s.change.corr(s[outcome])}
                rows.append(row)
    t = pd.DataFrame(rows)
    t.round(5).to_csv(OUT, index=False)
    print(t.round(4).T.to_string())


if __name__ == "__main__":
    main()
