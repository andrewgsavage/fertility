"""Regenerate every output: run each analysis/<SOURCE>/scripts/*.py entry point in dependency order.

    pixi run outputs            # every source folder
    pixi run outputs ONS HFD    # only these source folders

A script whose input data isn't downloaded is skipped with a "missing data" note
rather than stopping the run: either its own data/<SOURCE> folder is absent, or it
fails with FileNotFoundError on a path under data/. Downloads are
separate (see README.md); nothing here fetches data.
"""

import os
import re
import subprocess
import sys
import time

from common.paths import ANALYSIS, DATA_ROOT, REPO

# Modules other scripts import, or that only print a sample: they write nothing.
NOT_ENTRY_POINTS = {
    "analysis/eurostat/scripts/_common.py",
    "analysis/eurostat/scripts/abortion_by_age_national.py",
    "analysis/eurostat/scripts/scatter_chart.py",
    "analysis/eurostat/scripts/timeline_chart.py",
    "analysis/eurostat/scripts/young_fertility.py",
    "analysis/HFD/scripts/births_per_mother_period_grid.py",
    "analysis/HFD/scripts/births_per_mother_region_grid.py",
    "analysis/ONS/scripts/metrics.py",
    "analysis/ONS/scripts/pupils_leaving_age_uk.py",
    "analysis/ONS/scripts/births_per_mother_uk_ons.py",  # prints a sample from common/ons_births_per_mother.py
    "analysis/ONS/scripts/mdf_uk_ons.py",  # prints a sample from common/ons_mdf.py
    "analysis/NSO/scripts/download.py",  # downloads data; not part of regenerating outputs
    "analysis/NSO/scripts/births_by_order_download.py",  # downloads data; not part of regenerating outputs
    "analysis/FT/scripts/google_trends_app_stores.py",  # downloads data; not part of regenerating outputs
    "analysis/google_trends/scripts/height_surgery.py",  # downloads data; not part of regenerating outputs
    "analysis/time_use/scripts/mtf_yearly_percentages.py",  # run by a person, on ICPSR files agents may not open
    "analysis/ONS/scripts/lfs_household_living_arrangements.py",  # run by a person, on UK Data Service files
    "analysis/DWP/scripts/hbai_coupling_by_earnings.py",  # run by a person, on UK Data Service files
    "analysis/SURVEYS/scripts/pew_unlikely_children.py",  # run by a person, on Pew panel files
    "analysis/UKDS/scripts/run_ukds.py",  # run by a person, on UK Data Service files
    "analysis/UKDS/scripts/restricted_tables.py",  # imported by run_ukds.py's scripts
    "analysis/UKDS/scripts/ukhls_transitions.py",  # run through run_ukds.py
    "analysis/UKDS/scripts/was_coupling_by_wealth.py",  # run through run_ukds.py
    "analysis/UKDS/scripts/time_use_company.py",  # run through run_ukds.py
    "analysis/time_use/scripts/mtf_series.py",  # imported by the chart scripts
    "analysis/time_use/scripts/fetch_socialising.py",  # downloads data; not part of regenerating outputs
    "analysis/time_use/scripts/fetch_adult_socialising.py",  # downloads data; not part of regenerating outputs
}

# Scripts whose outputs other scripts read, in the order they must run. Everything
# else runs after these, alphabetically.
RUN_FIRST = [
    "analysis/ONS/scripts/dhsc_parity_by_age.py",  # -> analysis/eurostat/scripts/abortion_parity.py
    "analysis/NSO/scripts/births_by_order_rates.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/NSO/scripts/argentina_births_by_age.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/NSO/scripts/asia_births_by_age.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/NSO/scripts/more_births_by_age.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/NSO/scripts/china_births_by_age.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/HFC/scripts/mauritius_by_order.py",  # -> analysis/HFD/scripts/motherhood_probability.py, analysis/eurostat/scripts/change_matrix.py
    "analysis/eurostat/scripts/greece_by_order.py",  # -> same
    "analysis/ILO/scripts/coupling_ilo.py",  # -> common/coupling_hfd.py
    "analysis/FT/scripts/ft_birth_rates_everywhere.py",  # -> analysis/FT/scripts/ft_birth_rates_charts.py, ft_headline_checks.py
    "analysis/FT/scripts/ft_coupling.py",  # -> common/coupling_hfd.py
    "analysis/NSO/scripts/coupling_nso.py",  # -> common/coupling_hfd.py
    "analysis/NSO/scripts/married_cohabiting_marriage_rates.py",  # -> analysis/HFD/scripts/family_transition_boxes.py
    "analysis/UN/scripts/coupling_un.py",  # -> UN, DHS coupling charts
    "analysis/DHS/scripts/dhs_mothers.py",  # -> analysis/DHS/scripts/coupling_vs_mothers.py
    "analysis/ONS/scripts/parse_csv.py",  # -> build_plotly_map.py, build_plotly_scatter.py
    "analysis/ONS/scripts/parse_housing_csv.py",  # -> build_plotly_scatter.py
    "analysis/ONS/scripts/parse_population_csv.py",  # -> build_plotly_scatter.py
    "analysis/ONS/scripts/simplify_geojson.py",  # -> build_plotly_map.py
    "analysis/ILO/scripts/separated_ilo.py",  # -> analysis/ILO/scripts/separation_vs_second_birth.py
    "analysis/eurostat/scripts/lone_parents_divorce_europe.py",  # -> analysis/ILO/scripts/separation_vs_second_birth.py
    "analysis/ONS/scripts/coupling_by_age_ew.py",  # -> analysis/ONS/scripts/births_by_union_ew.py
    "analysis/ONS/scripts/coupling_by_education_census2021.py",  # -> analysis/HFD/scripts/coupling_since_2000.py
    "analysis/ONS/scripts/births_by_union_ew.py",  # -> analysis/HFD/scripts/couples_vs_births_per_couple.py
    "analysis/ACS/scripts/acs_births_by_union.py",  # -> analysis/HFD/scripts/couples_vs_births_per_couple.py
    "analysis/ACS/scripts/acs_births_by_education.py",  # -> analysis/ACS/scripts/fertility_by_education_us.py, analysis/NCHS/scripts/births_by_education_us.py, birth_rate_ratio_by_education_us.py
    "analysis/NSO/scripts/brazil_births_by_education.py",  # -> analysis/NSO/scripts/latam_fertility_by_education.py, analysis/eurostat/scripts/education_curves_facet.py
    "analysis/NSO/scripts/mexico_births_by_education.py",  # -> analysis/NSO/scripts/latam_fertility_by_education.py, analysis/eurostat/scripts/education_curves_facet.py
    "analysis/ACS/scripts/fertility_by_education_us.py",  # -> analysis/eurostat/scripts/education_curves_facet.py
    "analysis/NSO/scripts/colombia_fertility_by_education.py",  # -> analysis/eurostat/scripts/education_curves_facet.py
    "analysis/NSO/scripts/taiwan_fertility_by_education.py",  # -> analysis/eurostat/scripts/education_curves_facet.py
    "analysis/eurostat/scripts/fertility_by_education_nordic.py",  # -> same
    "analysis/eurostat/scripts/fertility_by_education_europe_curves.py",  # -> same
    "analysis/GGS/scripts/young_ideals_europe.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/GSS/scripts/ideal_by_cohort_us.py",  # -> analysis/eurostat/scripts/change_matrix.py
    "analysis/FT/scripts/smartphone_takeoff.py",  # -> analysis/eurostat/scripts/smartphone_milestones.py
]

# A script that reads its own source's data folder this way is skipped up front
# when that folder is absent.
OWN_DATA_RE = re.compile(r'data_dir\(\s*"(?P<src>[^"]+)"\s*\)')
TIMEOUT = 600  # seconds per script; the slowest takes well under a minute
MISSING_DATA_RE = re.compile(r"FileNotFoundError: .*[\\/]data[\\/][^\n]*")


def entry_points(sources=None):
    scripts = sorted(
        (p.relative_to(REPO).as_posix() for p in ANALYSIS.glob("*/scripts/*.py")),
        key=str.lower,
    )
    scripts = [s for s in scripts if s not in NOT_ENTRY_POINTS]
    first = [s for s in RUN_FIRST if s in scripts]
    ordered = first + [s for s in scripts if s not in first]
    if sources:
        wanted = {s.strip("/\\").lower() for s in sources}
        ordered = [s for s in ordered if s.split("/")[1].lower() in wanted]
    return ordered


def own_data_missing(script):
    source = script.split("/")[1]
    text = (REPO / script).read_text(encoding="utf-8")
    folder = DATA_ROOT / "data" / source  # not data_dir(), which raises if the files are in the old layout
    if OWN_DATA_RE.search(text) and not folder.exists():
        return folder.relative_to(DATA_ROOT).as_posix() + "/"
    return None


def run(script):
    """(status, detail) for one script: status is ran / skipped / failed."""
    missing = own_data_missing(script)
    if missing:
        return "skipped", f"missing data: {missing} not found"
    try:
        proc = subprocess.run(
            [sys.executable, str(REPO / script)],
            cwd=REPO,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return "failed", f"timed out after {TIMEOUT}s (a hung kaleido PNG export, if it writes PNGs; rerun it)"
    if proc.returncode == 0:
        return "ran", ""
    missing = MISSING_DATA_RE.search(proc.stderr)
    if missing:
        detail = missing.group(0).removeprefix("FileNotFoundError: ")
        for prefix in (p for root in (DATA_ROOT, REPO) for p in (str(root).replace("\\", "\\\\") + "\\\\", str(root) + os.sep)):
            detail = detail.replace(prefix, "")
        return "skipped", "missing data: " + detail
    lines = [line for line in proc.stderr.strip().splitlines() if line.strip()]
    return "failed", (lines[-1] if lines else f"exit code {proc.returncode}"), proc.stderr


def main(argv):
    scripts = entry_points(argv)
    if not scripts:
        print(f"No scripts found for {argv}", file=sys.stderr)
        return 2
    results = {"ran": [], "skipped": [], "failed": []}
    for i, script in enumerate(scripts, 1):
        start = time.perf_counter()
        status, detail, *stderr = run(script)
        took = time.perf_counter() - start
        print(f"[{i}/{len(scripts)}] {status:7} {script} ({took:.1f}s){'  ' + detail if detail else ''}", flush=True)
        if stderr:
            tail = stderr[0].strip().splitlines()[-12:]  # end of the traceback
            print("    " + "\n    ".join(tail), flush=True)
        results[status].append((script, detail))

    print(f"\nSummary: {len(results['ran'])} ran, {len(results['skipped'])} skipped, {len(results['failed'])} failed")
    for status in ("skipped", "failed"):
        for script, detail in results[status]:
            print(f"  {status}: {script}: {detail}")
    return 1 if results["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
