"""Make every table from the UK Data Service files in one go. For a person to run: the licence bars AI tools, so an
agent must not run this on the real files. research/ukds-run.md has the steps.

    pixi run python analysis/UKDS/scripts/run_ukds.py C:/Users/<you>/restricted/ukds

The folder must be outside the repo, with a subfolder per study number. Tables go in its checked/ folder. A study that
fails doesn't stop the others. Nothing printed names a file or quotes data, so the output can be shared.
"""

import argparse
import time
import traceback
from pathlib import Path

import time_use_company
import ukhls_transitions
import was_coupling_by_wealth

from common.restricted import check_folder, write_checked

SURVEYS = {"Understanding Society": ukhls_transitions, "Wealth and Assets Survey": was_coupling_by_wealth,
           "Time Use Surveys": time_use_company}


def run_all(root):
    done, failed = [], []
    for name, survey in SURVEYS.items():
        print(f"\n{name}", flush=True)
        start = time.time()
        try:
            table = survey.run(root)
            write_checked(table, root, survey.OUTPUT)
            survey.rt.compare(table)
            done.append(survey.OUTPUT)
        except survey.rt.Problem as e:
            failed.append(name)
            print(f"  FAILED: {e}")
        except Exception as e:  # the error's own message could quote data
            failed.append(name)
            where = traceback.extract_tb(e.__traceback__)
            ours = [f for f in where if Path(f.filename).parent == Path(__file__).parent][-1]
            print(f"  FAILED: {type(e).__name__} at {Path(ours.filename).stem} line {ours.lineno}")
        print(f"  {time.time() - start:.0f} seconds")
    print(f"\nTables to look at in {root / 'checked'}: {', '.join(done) or 'none'}")
    if failed:
        print(f"Failed: {', '.join(failed)}. Send the agent everything printed above.")
    return done, failed


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Make the tables from every UK Data Service survey.")
    ap.add_argument("folder", type=Path, help="folder outside the repo with a subfolder per study number")
    run_all(check_folder(ap.parse_args().folder))
