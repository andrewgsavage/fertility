"""US: how likely adults under 50 without children say they are to have any, by age and sex, from Pew Research Center's
American Trends Panel, Waves 37 (2018), 98 (2021) and 133 (2023). For a person to run: Pew's panel agreement bars
sharing the files, so an agent must not open them or run this on them. research/pew-atp-run.md has the steps.
Written from Pew's published codebook and toplines, without the data.

    pixi exec -s "python=3.13" -s "pandas<3" -s pyreadstat python analysis/SURVEYS/scripts/pew_unlikely_children.py
        C:/Users/<you>/restricted/pew

The folder must be outside the repo and hold the unzipped SPSS (.sav) files; subfolders are fine. Wave 150 (2024) is
used too if it is there and has the question. Writes
checked/pew_unlikely_children.csv into it: weighted percentages for groups of 100 or more, with n rounded to 10. It
prints which variables it used and gaps from Pew's published figures. Nothing else is written or printed.
"""

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # `pixi exec` doesn't put the repo on the import path

from common.restricted import MIN_N, check_folder, write_checked  # noqa: E402

YEARS = {37: 2018, 98: 2021, 133: 2023, 150: 2024}
OPTIONAL = {150}  # the 2024 profile survey: not known whether it asked the question
ANSWERS = {"very likely": "very", "somewhat likely": "somewhat", "not too likely": "not_too",
           "not at all likely": "not_at_all"}
AGE_LABELS = {"18-29": "18-29", "30-49": "30-49"}
SEX_LABELS = {"male": "men", "a man": "men", "man": "men", "female": "women", "a woman": "women", "woman": "women"}
# Toplines for non-parents 18-49: percentages (with no answer in the base) and sample size where printed.
PUBLISHED = {2018: dict(very=32, somewhat=29, not_too=16, not_at_all=21),
             2021: dict(very=26, somewhat=29, not_too=21, not_at_all=23, n=1617),
             2023: dict(very=23, somewhat=27, not_too=24, not_at_all=24, n=1916)}
MEASURES = {**{m: (m,) for m in ANSWERS.values()}, "unlikely": ("not_too", "not_at_all")}


class Problem(Exception):
    """Something the person needs to know about a file; its message never quotes data."""


def pick(columns, *patterns):
    """The first column matching a pattern, whatever its case."""
    for p in patterns:
        for c in columns:
            if re.fullmatch(p, c, re.IGNORECASE):
                return c
    raise Problem(f"no variable matching {' or '.join(patterns)}")


def recode(values, labels, wanted, name):
    """Codes to our names, through the file's own value labels, so a changed code order can't go unnoticed."""
    codes = {}
    for code, label in labels.items():
        key = re.sub(r"\s+", " ", str(label)).replace("\u2013", "-").strip().lower()
        if key in wanted:
            codes[code] = wanted[key]
    missing = set(wanted.values()) - set(codes.values())
    if missing:
        raise Problem(f"{name} has no value label for {', '.join(sorted(missing))}")
    return values.map(codes)


def load(path):
    """(year, one row per adult under 50 asked the question, names of the variables used)."""
    import pyreadstat

    header = pyreadstat.read_sav(path, metadataonly=True)[1]
    columns = header.column_names
    weight = pick(columns, r"WEIGHT_W\d+")
    wave = int(re.search(r"\d+$", weight)[0])
    if wave not in YEARS:
        raise Problem(f"Wave {wave} isn't one of {', '.join(map(str, YEARS))}")
    try:
        question = pick(columns, r"HAVEKIDS1_W\d+", r"HAVEKIDS1")
    except Problem as e:
        # the same question under another name; "more children" is the version for parents
        same = [c for c, label in header.column_names_to_labels.items()
                if re.search(r"likely.*\bhave (children|kids)", label or "", re.IGNORECASE)]
        if len(same) != 1:
            raise Problem(f"Wave {wave}, {e}, and {len(same)} variables with the question as their label"
                          + (f": {', '.join(same)}" if same else "")) from None
        question = same[0]
    age = pick(columns, r"F_AGECAT_FINAL", r"F_AGECAT")
    sex = pick(columns, r"F_GENDER_FINAL", r"F_GENDER", r"F_SEX_FINAL", r"F_SEX")
    # user_missing keeps refusals as codes: Pew counts them in the base
    d, meta = pyreadstat.read_sav(path, usecols=[question, weight, age, sex], user_missing=True)
    labels = meta.variable_value_labels
    out = pd.DataFrame({
        "answer": recode(d[question], labels.get(question, {}), ANSWERS, question).fillna("no_answer"),
        "age": recode(d[age], labels.get(age, {}), AGE_LABELS, age),
        "sex": recode(d[sex], labels.get(sex, {}), SEX_LABELS, sex),
        "w": d[weight]})
    # In 2018 and 2021 men up to 59 were asked too; the age bands leave them out.
    return YEARS[wave], out[d[question].notna() & out.age.notna() & (out.w > 0)], [question, weight, age, sex]


def tabulate(year, d):
    rows = []
    for sex in ["all", "women", "men"]:
        for age in ["18-49", "18-29", "30-49"]:
            g = d[((d.sex == sex) | (sex == "all")) & ((d.age == age) | (age == "18-49"))]
            if len(g) < MIN_N:
                continue
            deff = len(g) * (g.w**2).sum() / g.w.sum() ** 2  # Kish: unequal weights only
            for measure, answers in MEASURES.items():
                p = g.w[g.answer.isin(answers)].sum() / g.w.sum()
                rows.append(dict(year=year, sex=sex, age=age, measure=measure, percent=round(100 * p, 1),
                                 se=round(100 * np.sqrt(p * (1 - p) / len(g) * deff), 1), n=len(g)))
    return pd.DataFrame(rows)


def compare(t):
    """Gaps from the toplines, for the person to paste back."""
    ok = True
    for year, published in PUBLISHED.items():
        g = t[(t.year == year) & (t.sex == "all") & (t.age == "18-49")].set_index("measure")
        if g.empty:
            continue
        gaps = {m: g.percent[m] - v for m, v in published.items() if m != "n"}
        ok &= max(map(abs, gaps.values())) <= 1
        line = ", ".join(f"{m} {v:+.1f}" for m, v in gaps.items())
        if "n" in published:
            n = int(g.n.iloc[0])
            ok &= abs(n - published["n"]) <= 0.02 * published["n"]
            line += f"; sample {n - published['n']:+d} of {published['n']}"
        print(f"{year} minus Pew's published figures, in points: {line}")
    print("Matches the published figures." if ok else "CHECK: a gap is over 1 point, or a sample over 2%. Tell the agent.")
    return ok


def process(folder):
    tables = {}
    for path in sorted(folder.rglob("*.sav")):
        try:
            year, d, used = load(path)
        except Problem as e:
            print(f"SKIPPED a file: {e}")
            continue
        except Exception as e:  # noqa: BLE001 - the message could quote data, so give only its type
            print(f"SKIPPED a file: couldn't read it ({type(e).__name__})")
            continue
        if year in tables:
            sys.exit(f"Two files for {year}: leave one of each wave in the folder.")
        tables[year] = tabulate(year, d)
        print(f"{year}: used {', '.join(used)}")
    if not tables:
        sys.exit("No usable .sav files found. Unzip the downloads first.")
    for wave, year in YEARS.items():
        if year not in tables and wave not in OPTIONAL:
            print(f"MISSING: Wave {wave} ({year})")
    t = pd.concat([tables[y] for y in sorted(tables)], ignore_index=True)
    compare(t)
    t["n"] = (t.n / 10).round().astype(int) * 10
    return t


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    folder = check_folder(parser.parse_args().folder)
    print("Wrote", write_checked(process(folder), folder, "pew_unlikely_children.csv").name, "in the checked folder")


if __name__ == "__main__":
    main()
