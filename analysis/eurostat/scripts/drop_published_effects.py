"""Change in TFR that published effects of unemployment and house prices imply for each country, 2010-2022.

- Unemployment: elasticity of TFR -0.08 (Comolli 2017, 31 European countries and the US, 2000-13; youth
  unemployment almost identical) applied to the change in the youth unemployment rate (World Bank, ILO modelled).
- House prices: births +1.6% per 10% rise (Dettling & Kearney 2014, p. 28, US, current-year births) applied to
  the change in the price-to-income ratio (OECD). The published effect is of prices, not prices relative to income.

TFR: drop_by_age.rates(), countries where it fell by more than 0.1 from 2010 to 2022 (England & Wales uses UK factors).

Output: analysis/eurostat/outputs/drop_published_effects.csv.
"""

import numpy as np
import pandas as pd

import change_matrix as cm
from common.paths import outputs_dir
from drop_by_age import LABEL, rates
from smartphone_milestones import COUNTRIES

A, B = 2010, 2022
ELASTICITY, PER_PRICE = -0.08, 0.16


def main():
    f = cm.load_factors()
    u, h = f["youth_unemployment"], f["price_to_income"]
    rows = []
    for c, t in rates().items():
        if A not in t.index or B not in t.index:
            continue
        a, b = t.loc[A].sum(), t.loc[B].sum()
        r = dict(iso=c, country=LABEL.get(c, COUNTRIES[c][0]), tfr_2010=a, tfr_2022=b, change=b - a)
        s = u.get(c, {})
        if A in s and B in s:
            r.update(unemp_2010=s[A], unemp_2022=s[B], from_unemployment=a * ((s[B] / s[A]) ** ELASTICITY - 1))
        if A - 1 in s and B - 1 in s:
            r["from_unemployment_lagged"] = a * ((s[B - 1] / s[A - 1]) ** ELASTICITY - 1)
        s = h.get(c, {})
        if A in s and B in s:
            r.update(price_change=100 * (s[B] / s[A] - 1), from_prices=a * PER_PRICE * (s[B] / s[A] - 1))
        rows.append(r)
    d = pd.DataFrame(rows)
    d["both"] = d.from_unemployment + d.from_prices
    d.round(4).to_csv(outputs_dir("eurostat") / "drop_published_effects.csv", index=False)
    x = d[d.change < -0.1].sort_values("change")
    print(x.round(3).to_string())
    for k in ("from_unemployment", "from_unemployment_lagged", "from_prices", "both"):
        v = x[k].dropna()
        s = -100 * v / -x.change[v.index]
        print(k, "n", len(v), "median %.3f" % v.median(), "up", (v > 0).sum(), "median share of fall explained %.0f%%" % s.median(), "max", s.max().round(0), x.country[s.idxmax()])
    print("not falling", len(d) - len(x))


if __name__ == "__main__":
    main()
