"""Coupling and dependent children by age and own wealth in Great Britain, from the Wealth and Assets Survey (study 7215).

Run by a person through run_ukds.py. Variable names and codes are from public code that uses the data: SimPaths and
Laurence O'Brien's was-pension-wealth. The names change between rounds, and carry the wave (w5) or round (r5), sometimes both
in one file.
"""

import pandas as pd

import restricted_tables as rt

STUDY, OUTPUT = "7215", "was_coupling_by_wealth.csv"
ROUNDS = {n: f"{2004 + 2 * n}-{2006 + 2 * n}" for n in range(1, 10)}  # round 1 is 2006-2008
BAND = {4: "16-19", 5: "20-24", 6: "25-29", 7: "30-34", 8: "35-39", 9: "40-44"}  # DVAge17, five-year bands

COUPLE = [1, 2, 7, 8]  # DVMrDF, marital status in practice: married, cohabiting, and the same for same-sex couples


def wanted(n):
    def named(*stems):
        return [s + suffix for s in stems for suffix in (f"r{n}", f"w{n}")]

    return {
        "home": named("case"), "number": named("person"), "age": named("dvage17"), "sex": named("sex"),
        "status": named("dvmrdf"), "child": named("hasdep"),
        # In round 8 the "old" total values pensions as earlier rounds did.
        "wealth": [f"p_totwlth_oldr{n}", *named("p_totwlth")],
        "weight": [f"r{n}xsperswgt", f"w{n}xsperswgt", f"r{n}xshhwgt", f"w{n}xshhwgt", f"w{n}xswgt", f"xs_calwgtw{n}",
                   f"xs_wgtw{n}", f"r{n}xs_nonproxy_wgt"],
    }


def load(path, n):
    """Adults in one round, and notes on what it lacks."""
    d = rt.read(path, wanted(n), ["home", "number", "age", "sex", "status", "weight"])
    notes = []
    out = pd.DataFrame({"person": d.home.astype(str) + "/" + d.number.astype(str), "period": ROUNDS[n]})
    out["band"], out["sex"], out["weight"] = d.age.map(BAND), d.sex.map(rt.SEXES), d.weight
    out["partner"] = d.status.isin(COUPLE).astype(float).where(d.status > 0)
    if "child" in d:
        out["dependent_child"] = d.child.map({1: 1.0, 2: 0.0})
        if out.dependent_child.isna().mean() > 0.6:
            out = out.drop(columns="dependent_child")
            notes.append("HASDEP isn't coded 1 and 2")
    else:
        notes.append("no HASDEP")
    if "wealth" in d:
        out["wealth"] = d.wealth
    else:
        notes.append("no personal wealth")
    out = out[(out.weight > 0) & out.band.notna() & out.sex.notna()].reset_index(drop=True)
    if "wealth" in out:
        out["wealth_third"] = rt.thirds(out.wealth, out.weight, [out.sex, out.band])
    if out.partner.isna().mean() > 0.05:
        notes.append("CHECK: DVMRDF is missing for many people")
    if not out.empty and not 0.3 < (out.partner * out.weight).sum() / out.weight[out.partner.notna()].sum() < 0.85:
        notes.append("CHECK: the share with a partner looks misread. Tell the agent")
    return out, notes


def run(root):
    table, found = [], {}
    for path in rt.stata_files(root / STUDY):
        names = rt.variables(path)
        for n in ROUNDS:
            if n not in found and all(any(f"{stem}{s}{n}" in names for s in "rw") for stem in ("person", "dvage17")):
                try:
                    d, notes = load(path, n)
                except rt.Problem as e:
                    print(f"  round {n}: a file has {e}")
                    continue
                if not d.empty:
                    found[n] = [f"{'; '.join(notes) or 'complete'}"]
                    measures = [m for m in ("partner", "dependent_child") if m in d]
                    table += rt.rows(d, measures, "all")
                    if "wealth_third" in d:
                        table += rt.rows(d, measures, "wealth_third")
    absent = [n for n in range(1, max(found, default=0)) if n not in found]
    if absent:
        print(f"  MISSING rounds: {', '.join(map(str, absent))}")
    for n in sorted(found):
        print(f"  round {n} ({ROUNDS[n]}): {found[n][0]}")
    if not table:
        raise rt.Problem("no person file with the expected variables")
    return rt.finish(table)
