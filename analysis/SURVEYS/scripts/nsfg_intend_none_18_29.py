"""US: childless women and men aged 18-29 who don't intend any children, NSFG 2006-10 to 2024-25, in total and by how
they answered, to set beside Pew's panel (pew_unlikely_children.py), whose youngest age band is 18-29.

INTENT 2 among 1-3, weighted, with standard errors linearised over strata and sampling units. FTFMODE is 1 face to face,
2 web, from 2022-23; before that everyone was face to face. The 2024-25 male file is left out if not held.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py for URLs)
Output: research/data/survey_nsfg_intend_none_18_29.csv
"""

import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from nsfg_measures import DIR, OUT, WAVES, read

FILES = {p: WAVES[p] for p in ["2006-2010", "2011-2013", "2013-2015", "2015-2017", "2017-2019", "2022-2023"]}
FILES["2024-2025"] = ("NSFG_2024_2025_FemRespPUFData.sas7bdat", None,
                      "NSFG_2024_2025_MaleRespPUFData.sas7bdat", None, "wgt2024_2025")


def load(period, sex):
    fd, fs, md, ms, w = FILES[period]
    dat, dct = (fd, fs) if sex == "women" else (md, ms)
    if not (DIR / dat).exists():
        return None
    kids = "parity" if sex == "women" else "biokids" if dct else "evbiokid"
    design = ["sest", "secu"] if dct else ["vest", "vecl"]
    d = read(dat, dct, ["ager", "intent", kids, w, *design] + ([] if dct else ["ftfmode"]))
    d = d.rename(columns={w: "w", design[0]: "stratum", design[1]: "psu"})
    k = d[kids]
    d["childless"] = (k == 5) | k.isna() if kids == "evbiokid" else k == 0
    d["mode"] = d.ftfmode.map({1: "face to face", 2: "web"}) if "ftfmode" in d else "face to face"
    d["none"] = d.intent.map({1: 0.0, 2: 1.0, 3: 0.0})
    return d


def share(d, keep):
    """Weighted share and its standard error, keeping the whole file's design for the subgroup."""
    w = d.w.where(keep, 0.0)
    p = (w * d.none.fillna(0)).sum() / w.sum()
    z = (w * (d.none.fillna(0) - p) / w.sum()).groupby([d.stratum, d.psu]).sum()
    var = sum(len(g) / (len(g) - 1) * ((g - g.mean()) ** 2).sum() for _, g in z.groupby(level=0) if len(g) > 1)
    return 100 * p, 100 * np.sqrt(var), int(keep.sum())


def main():
    jobs = [(p, s) for s in ["women", "men"] for p in FILES]
    with ThreadPoolExecutor(3) as pool:
        data = list(pool.map(lambda j: load(*j), jobs))
    rows = []
    for (period, sex), d in zip(jobs, data):
        if d is None:
            print("not held:", period, sex, file=sys.stderr)
            continue
        base = d.ager.between(18, 29) & d.childless & d.none.notna()
        for mode in ["all", *sorted(d["mode"].dropna().unique())]:
            p, se, n = share(d, base & ((d["mode"] == mode) | (mode == "all")))
            rows.append(dict(year=period, sex=sex, age="18-29", mode=mode, percent=round(p, 1), se=round(se, 1), n=n))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "survey_nsfg_intend_none_18_29.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(t.to_string())


if __name__ == "__main__":
    main()
