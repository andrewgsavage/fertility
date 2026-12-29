"""US birth rates by mother's age, for each state and DC, every year 2009-2024.

Reads the table "Birth rates, by age of mother: United States, each state and territory" (table 12, 8 or 6)
in the yearly report Births: Final Data. Births per 1,000 women, by place of residence. A missing value is
one the report suppresses (fewer than 20 births).

Inputs (download into data/NCHS/nvsr/ - not tracked in git), renamed births_final_<year>.pdf, from
  https://www.cdc.gov/nchs/data/nvsr/ + PATHS[year]

Output: analysis/NCHS/outputs/birth_rates_by_state_us.csv
"""

import re
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
import pypdf

from common.paths import data_dir, outputs_dir

PATHS = {
    2009: "nvsr60/nvsr60_01.pdf", 2010: "nvsr61/nvsr61_01.pdf", 2011: "nvsr62/nvsr62_01.pdf",
    2012: "nvsr62/nvsr62_09.pdf", 2013: "nvsr64/nvsr64_01.pdf", 2014: "nvsr64/nvsr64_12.pdf",
    2015: "nvsr66/nvsr66_01.pdf", 2016: "nvsr67/nvsr67_01.pdf", 2017: "nvsr67/nvsr67_08-508.pdf",
    2018: "nvsr68/nvsr68_13-508.pdf", 2019: "nvsr70/nvsr70-02-508.pdf", 2020: "nvsr70/nvsr70-17.pdf",
    2021: "nvsr72/nvsr72-01.pdf", 2022: "nvsr73/nvsr73-02.pdf", 2023: "nvsr74/nvsr74-1.pdf",
    2024: "nvsr75/nvsr75-02.pdf",
}
FIPS = {
    "Alabama": 1, "Alaska": 2, "Arizona": 4, "Arkansas": 5, "California": 6, "Colorado": 8, "Connecticut": 9,
    "Delaware": 10, "District of Columbia": 11, "Florida": 12, "Georgia": 13, "Hawaii": 15, "Idaho": 16,
    "Illinois": 17, "Indiana": 18, "Iowa": 19, "Kansas": 20, "Kentucky": 21, "Louisiana": 22, "Maine": 23,
    "Maryland": 24, "Massachusetts": 25, "Michigan": 26, "Minnesota": 27, "Mississippi": 28, "Missouri": 29,
    "Montana": 30, "Nebraska": 31, "Nevada": 32, "New Hampshire": 33, "New Jersey": 34, "New Mexico": 35,
    "New York": 36, "North Carolina": 37, "North Dakota": 38, "Ohio": 39, "Oklahoma": 40, "Oregon": 41,
    "Pennsylvania": 42, "Rhode Island": 44, "South Carolina": 45, "South Dakota": 46, "Tennessee": 47,
    "Texas": 48, "Utah": 49, "Vermont": 50, "Virginia": 51, "Washington": 53, "West Virginia": 54,
    "Wisconsin": 55, "Wyoming": 56,
}
COLUMNS = ["birth_rate", "gfr", "tfr", "10-14", "15-19", "15-17", "18-19", "20-24", "25-29", "30-34", "35-39",
           "40-44", "45-49"]
ROW = re.compile(r"^(" + "|".join(sorted(FIPS, key=len, reverse=True)) + r")[ .…]*((?:(?:[\d,]+\.\d|\*)\s*){13})$",
                 re.M)


def read(year):
    rows = {}
    for page in pypdf.PdfReader(data_dir("NCHS") / "nvsr" / f"births_final_{year}.pdf").pages:
        text = page.extract_text()
        if not re.search(r"Birth rates, by age of mother: United States,? each state", text):
            continue
        text = text.replace("  1 1.7 59.4", " 11.7 59.4")  # Oregon 2011: the PDF text splits the number
        text = re.sub(r"\n(yland)?( *\. \.)", r"\1\2", text)  # a name cut from the rest of its row
        for name, values in ROW.findall(text):
            v = [None if x == "*" else float(x.replace(",", "")) for x in values.split()]
            rows.setdefault(name, {"year": year, "state": name, "fips": FIPS[name], **dict(zip(COLUMNS, v))})
    missing = set(FIPS) - set(rows)
    if missing:
        raise ValueError(f"{year}: no row for {sorted(missing)}")
    return list(rows.values())


def main():
    with ProcessPoolExecutor(5) as ex:
        d = pd.DataFrame([r for rows in ex.map(read, PATHS) for r in rows]).sort_values(["year", "fips"])
    bands = ["10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"]
    gap = (d[bands].sum(axis=1, min_count=1) * 5 - d.tfr).abs()  # the table's own total, as a check on the parsing
    if gap.max() > 20:
        raise ValueError(d[gap > 20])
    d.to_csv(outputs_dir("NCHS") / "birth_rates_by_state_us.csv", index=False)
    print(len(d), "rows; largest gap to the printed TFR", round(gap.max(), 1))


if __name__ == "__main__":
    main()
