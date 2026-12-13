"""US births and abortions per 1,000 women by age, 1973-2020, from Guttmacher's appendix tables 3 and 6.

Input (not tracked in git): data_dir("SURVEYS")/guttmacher/pregnancies-births-abortions-us-1973-2020-appendix-tables.xlsx
  https://www.guttmacher.org/sites/default/files/report_downloads/pregnancies-births-abortions-us-1973-2020-appendix-tables.xlsx
Output: research/data/guttmacher_us_births_abortions.csv
Run from the repo root: pixi run python analysis/SURVEYS/scripts/guttmacher_us.py
"""

import pandas as pd

from common.paths import REPO, data_dir

XLSX = data_dir("SURVEYS") / "guttmacher" / "pregnancies-births-abortions-us-1973-2020-appendix-tables.xlsx"
CSV = REPO / "research" / "data" / "guttmacher_us_births_abortions.csv"


def table(sheet):
    d = pd.read_excel(XLSX, sheet_name=sheet, header=None, dtype=str)
    head = next(i for i in d.index if "15–17" in d.loc[i].tolist())
    cols = {str(d.loc[head, c]).strip(): c for c in d.columns}
    d = d[d[0].astype(str).str.fullmatch(r"\d{4}")]
    ages = ["15–17", "18–19", "20–24", "25–29"]
    out = pd.DataFrame({a: pd.to_numeric(d[cols[a]].str.strip()) for a in ages})
    out.index = d[0].astype(int)
    return out


if __name__ == "__main__":
    parts = [table(s).stack().rename(n) for s, n in (("Table 3", "abortion_rate"), ("Table 6", "birth_rate"))]
    out = pd.concat(parts, axis=1).rename_axis(["year", "age"]).reset_index()
    assert out.year.between(1973, 2020).all() and len(out) == 48 * 4 and out.notna().all().all()
    out.to_csv(CSV, index=False, lineterminator="\n", encoding="utf-8")
    print(len(out))
