"""Read dating, and going out after 2017, off published charts of Monitoring the Future.

Images in data/time_use/:
  mast_2020_page-03.png     page 3 at 400 dpi of the MAST Center brief (Eickmeyer et al. 2020), figure 1:
                            % who ever go on dates, 8th, 10th and 12th grade, 1976-2017 (Child Trends)
  nuance_pill_2026_mtf.png  % of 12th graders who never date, by sex, 1995-2025
  burge_2025_going_out.png  % of 12th graders who go out once a week or less, 1995-2021
The two blog charts extend 12th grade past 2017 as 100 minus their value (mean of the sexes for dating);
main() prints how far they are from the earlier series in the years they share.

Output: intermediate/mtf_dating_and_later.csv (measure, grade, year, percent, source).
"""

import numpy as np
import pandas as pd
from PIL import Image

from common.paths import data_dir, intermediate_dir


def pixels(name):
    return np.asarray(Image.open(data_dir("time_use") / name).convert("RGB")).astype(int)


def near(img, rgb, tol):
    return np.abs(img - np.array(rgb)).sum(axis=2) < tol


def child_trends():
    """Dashed lines: the middle of the stroke in each pixel column, interpolated across the gaps."""
    img, k = pixels("mast_2020_page-03.png"), 400 / 72  # k: pixels per PDF point
    top, bottom, left, step = 402.18, 574.37, 73.10, (570.02 - 73.10) / 46  # 100%, 0%, axis start, one year
    y0, y1 = int(top * k), int(bottom * k)
    rows = []
    for grade, rgb in ((8, (63, 60, 129)), (10, (1, 64, 137)), (12, (0, 45, 98))):
        hit = near(img[y0:y1], rgb, 24)
        cols = [c for c in range(int(left * k), int((left + 46 * step) * k)) if hit[:, c].sum() >= 3]
        mid = [np.flatnonzero(hit[:, c]).mean() + y0 for c in cols]
        for year in range(1976 if grade == 12 else 1991, 2018):
            x = (left + (year - 1976 + 0.5) * step) * k
            rows.append(("dating", grade, year, 100 * (bottom - np.interp(x, cols, mid) / k) / (bottom - top)))
    return rows


def markers(img, rgb, x0, x1, years, row0, row1, v1, half):
    """Values of point markers: middle of the marker's colour in a narrow window at each year.
    row0, row1: pixel rows of 0 and v1 %."""
    out = {}
    for i, year in enumerate(years):
        x = round(x0 + i * (x1 - x0) / (len(years) - 1))
        r = np.flatnonzero(near(img[:, x - half:x + half + 1], rgb, 60).any(axis=1))
        r = r[(r < row0) & (r > 200 if v1 == 60 else r > 60)]
        out[year] = v1 * (row0 - (r.min() + r.max()) / 2) / (row0 - row1)
    return pd.Series(out)


def main():
    d = pd.DataFrame(child_trends(), columns=["measure", "grade", "year", "percent"]).assign(source="child_trends")
    img, years = pixels("nuance_pill_2026_mtf.png"), range(1995, 2026)
    sexes = [markers(img, (102, 194, 165), a, b, years, 955, 254.5, 60, 2) for a, b in ((148.5, 876), (988.5, 1716.5))]
    dating = 100 - (sexes[0] + sexes[1]) / 2
    out = 100 - markers(pixels("burge_2025_going_out.png"), (0, 100, 0), 178, 1519, range(1995, 2022), 871, 103, 50, 7)
    t = pd.read_csv(intermediate_dir("time_use") / "twenge_2019_figures.csv")
    for s, measure, old, source in ((dating, "dating", d, "nuance_pill"), (out, "going_out", t, "burge")):
        o = old[(old.measure == measure) & (old.grade == 12)].set_index("year").percent
        gap = (s - o).dropna()
        print(f"{measure}, 12th grade: {source} minus earlier series 1995-2017: mean {gap.mean():+.2f}, "
              f"largest {gap.abs().max():.2f}; 2015-17 {gap.loc[2015:].round(1).tolist()}")
        new = s[s.index > 2017]
        d = pd.concat([d, pd.DataFrame(dict(measure=measure, grade=12, year=new.index, percent=new.values,
                                            source=source))])
    d["percent"] = d.percent.round(1)
    d.to_csv(intermediate_dir("time_use") / "mtf_dating_and_later.csv", index=False)
    print([s.round(1).tolist() for s in sexes])
    print(d.pivot_table(index=["measure", "grade"], columns="year", values="percent").T.to_string())


if __name__ == "__main__":
    main()
