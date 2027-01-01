"""National Longitudinal Surveys of Youth: read columns from the full public-use zips, and weighted shares with intervals.

The zips (https://www.nlsinfo.org/accessing-data-cohorts) unpack to about 7-8 GB, so the .csv is read from the zip and the columns
used are kept as a small file next to it. Unpack only the .sdf list of variables.
"""

import io
import math
import re
import zipfile

import numpy as np
import pandas as pd

from common.paths import data_dir


def read_columns(folder, stem, cache, pick):
    """Columns for which pick(question name, year, title) gives a new name. Kept in data_dir(folder)/cache; delete it to reread."""
    src = data_dir(folder)
    if (src / cache).exists():
        return pd.read_csv(src / cache)
    want = {}
    with open(src / f"{stem}.sdf", encoding="latin-1") as f:
        for line in f:
            m = re.match(r"([A-Z]\d{5}\.\d\d)\s+(\S+)\s+(.*?)\s{2,}(\S+)\s*$", line)
            name = m and pick(m[4], m[2], m[3])
            if name:
                assert name not in want.values(), name
                want[m[1].replace(".", "")] = name
    rows = []
    with zipfile.ZipFile(src / f"{stem}.zip").open(f"{stem}.csv") as raw:
        f = io.BufferedReader(raw, 1 << 22)
        header = [h.strip().strip('"') for h in f.readline().decode("latin-1").split(",")]
        cols = [(i, want[h]) for i, h in enumerate(header) if h in want]
        assert len(cols) == len(want)
        for line in f:
            cut = np.concatenate([[-1], np.flatnonzero(np.frombuffer(line, np.uint8) == 44), [len(line)]])
            assert len(cut) == len(header) + 1
            rows.append([int(line[cut[i] + 1:cut[i + 1]].strip().strip(b'"')) for i, _ in cols])
    d = pd.DataFrame(rows, columns=[c for _, c in cols])
    d.to_csv(src / cache, index=False)
    return d


def share(t, col):
    """Weighted % with a 95% interval on the logit scale: (estimate, low, high, people). Needs id, weight, stratum and psu."""
    t = t[t[col].notna()]
    w, x = t.weight, t[col]
    p = (w * x).sum() / w.sum()
    z = (w * (x - p) / w.sum()).groupby([t.stratum, t.psu]).sum()
    var = 0
    for _, g in z.groupby(level=0):
        n = len(g)
        var += n / (n - 1) * ((g - g.mean()) ** 2).sum() if n > 1 else g.iloc[0] ** 2
    lo, hi = (1 / (1 + math.exp(-(math.log(p / (1 - p)) + s * 1.96 * math.sqrt(var) / (p * (1 - p))))) for s in (-1, 1))
    return round(100 * p, 1), round(100 * lo, 1), round(100 * hi, 1), t.id.nunique()
