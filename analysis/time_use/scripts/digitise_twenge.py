"""Read yearly values off figures 1-3 of Twenge, Spitzberg and Campbell 2019 (Monitoring the Future).

The images (data/time_use/fig1.jpg to fig3.jpg) come from the reproduction at
https://www.ggd.world/p/the-global-collapse-of-coupling-and. SEEDS are values read by eye; each is
snapped to the centre of the nearest stroke in that year's pixel column. Output:
intermediate/twenge_2019_figures.csv.
"""

import numpy as np
import pandas as pd
from PIL import Image

from common.paths import data_dir, intermediate_dir

# axis: value -> pixel row for two gridlines, and pixel columns of 1976 and 2017.
FIGS = {
    "friends": dict(file="fig1.jpg", rows=((55, 29), (25, 1074)), cols=(154, 1188)),
    "parties": dict(file="fig2.jpg", rows=((80, 78), (50, 1002)), cols=(157, 1205)),
    "going_out": dict(file="fig3.jpg", rows=((80, 72), (40, 1068)), cols=(157, 1190)),
}
SEEDS = {
    ("friends", 12): "52.3 51.6 52.1 51.4 51.3 49.9 48.1 47.7 47.1 47.2 48.9 47.1 51.2 50.4 49.1 46.8 47.1 46.2 46.6 46.0 48.8 47.2 46.3 48.0 46.2 46.3 44.7 43.9 45.5 43.0 43.8 43.9 43.5 40.5 43.3 39.1 38.9 35.0 32.1 32.2 30.8 27.6",
    ("friends", 10): "52.1 49.1 48.7 48.1 47.0 48.7 48.8 47.2 47.4 47.0 45.9 44.2 44.1 42.0 43.1 43.7 43.5 42.2 40.1 37.9 36.6 34.3 30.7 28.7 27.0 27.0 25.9",
    ("friends", 8): "53.5 50.4 49.7 48.8 49.2 50.1 48.9 47.8 46.5 46.0 45.8 44.0 44.6 44.6 43.7 44.6 43.3 43.3 42.7 40.8 36.9 33.6 33.3 31.4 29.7 29.0 26.1",
    ("parties", 12): "71.0 72.9 73.0 75.8 74.3 73.9 74.4 76.1 74.5 73.7 75.7 76.5 75.7 75.1 73.7 71.3 72.9 71.8 72.1 70.1 71.0 72.0 72.2 73.7 71.3 71.4 72.0 70.5 70.8 69.8 67.9 67.9 68.5 66.8 66.5 63.6 63.9 59.2 56.7 54.7 52.5 51.8",
    ("parties", 10): "78.7 79.0 78.2 78.2 78.3 78.9 79.1 78.1 78.8 78.9 77.4 75.5 73.6 73.2 72.8 74.2 74.5 73.3 72.5 71.6 70.2 67.7 64.9 61.8 59.5 57.5 57.9",
    ("parties", 8): "75.0 75.9 74.7 74.1 74.9 76.3 75.8 75.9 76.0 75.9 74.9 73.0 71.1 71.0 70.9 71.6 71.2 71.1 70.4 69.5 69.2 66.7 65.2 63.3 63.0 60.6 59.7",
    ("going_out", 12): "79.8 79.7 81.0 80.9 79.4 78.4 78.1 78.3 77.5 78.8 78.2 79.5 79.6 79.1 78.1 78.1 78.3 77.2 76.7 78.3 77.3 77.2 77.2 76.8 76.8 77.0 77.7 76.5 76.5 75.4 74.9 74.7 74.7 74.3 73.8 70.4 71.0 68.0 65.4 64.3 63.3 61.9",
    ("going_out", 10): "67.9 68.0 69.1 68.8 69.1 70.1 69.7 68.3 66.3 65.8 67.3 66.6 63.8 63.2 62.9 63.9 63.7 62.6 63.1 62.1 60.6 57.8 54.0 50.9 49.3 48.5 48.6",
    ("going_out", 8): "63.1 64.2 61.9 62.9 63.5 63.9 64.5 64.4 63.3 62.9 62.4 61.0 59.4 59.0 59.2 59.4 58.9 59.2 58.6 57.5 56.5 54.7 52.2 49.8 49.7 46.6 45.2",
}
REACH = 12  # px either side of the seed to look for the stroke


def main():
    rows = []
    for (measure, grade), seeds in SEEDS.items():
        f = FIGS[measure]
        img = np.asarray(Image.open(data_dir("time_use") / f["file"]).convert("L")).astype(int)
        (v0, r0), (v1, r1) = f["rows"]
        px = (r1 - r0) / (v0 - v1)
        first = 1976 if grade == 12 else 1991
        seeds = [float(s) for s in seeds.split()]
        assert len(seeds) == 2017 - first + 1, (measure, grade, len(seeds))
        for year, seed in enumerate(seeds, first):
            c = round(f["cols"][0] + (year - 1976) * (f["cols"][1] - f["cols"][0]) / 41)
            row = r0 + (v0 - seed) * px
            lo = round(row) - REACH
            col = img[lo:lo + 2 * REACH + 1, c - 1:c + 2].mean(axis=1)
            hit = col < 90 if grade != 10 else (col > 110) & (col < 185)
            runs, start = [], None
            for i, h in enumerate([*hit, False]):
                if h and start is None:
                    start = i
                elif not h and start is not None:
                    if i - start >= 4:  # gridlines are thinner
                        runs.append((start + i - 1) / 2 + lo)
                    start = None
            best = min(runs, key=lambda r: abs(r - row), default=None)
            value = seed if best is None else v0 - (best - r0) / px
            rows.append((measure, grade, year, round(value, 1), seed, best is not None))
    d = pd.DataFrame(rows, columns=["measure", "grade", "year", "percent", "by_eye", "snapped"])
    d.to_csv(intermediate_dir("time_use") / "twenge_2019_figures.csv", index=False)
    print(d.groupby(["measure", "grade"]).apply(
        lambda g: pd.Series({"snapped": g.snapped.mean(), "max_move": (g.percent - g.by_eye).abs().max()}),
        include_groups=False))


if __name__ == "__main__":
    main()
