"""Factor influence graph and its table of links between factors.

Writes docs/_static/factor-graph.html and the table in docs/factors/factor-links.md (between the
links markers). Arrows into partnership formation and the two conditional rates come from the marks
in docs/factors/index.md: Single -> couple, Couple -> first birth, Second+ cond. ASFR (solid for a
tick, dashed for ?, none for a cross). Arrows between factors come from LINKS below, with what the
repo's sources say about each.

Run after changing a mark or a link: pixi run python sources/factor_graph.py
"""

import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
INDEX = REPO / "docs" / "factors" / "index.md"
PAGE = REPO / "docs" / "factors" / "factor-links.md"
GRAPH = REPO / "docs" / "_static" / "factor-graph.html"
START, END = "<!-- links start -->", "<!-- links end -->"

# node id -> (row name in the factor table, label in the graph if it needs line breaks)
NODES = {
    "leavehome": ("Leaving home", None),
    "form": ("Partnership formation", None),
    "stable": ("Partnership stability", None),
    "sexinact": ("Sexual inactivity", None),
    "afb": ("Age at first birth", None),
    "infert": ("Female age-related infertility", "Female age-related<br>infertility"),
    "sperm": ("Falling sperm counts", None),
    "edu": ("Education", None),
    "debt": ("Student debt", None),
    "femp": ("Female employment", None),
    "penalty": ("Motherhood earnings penalty", "Motherhood<br>earnings penalty"),
    "hours": ("Long working hours", None),
    "insecure": ("Job insecurity", None),
    "men": ("Left-behind young men", None),
    "price": ("House prices and home ownership", "House prices and<br>home ownership"),
    "rent": ("Rents", None),
    "size": ("Home size", None),
    "childcare": ("Childcare costs", None),
    "cost": ("Cost of raising children", None),
    "income": ("Income level", None),
    "uncert": ("Economic uncertainty", None),
    "pleave": ("Parental leave", None),
    "benefits": ("Child benefits and tax credits", "Child benefits<br>and tax credits"),
    "provision": ("Childcare provision", None),
    "tax": ("Tax system", None),
    "pensions": ("Pensions and welfare state", "Pensions and<br>welfare state"),
    "carseat": ("Car-seat rules", None),
    "ratios": ("Childcare staff ratios", None),
    "planning": ("Planning rules", None),
    "contra": ("Contraception", None),
    "abortion": ("Abortion", None),
    "sexed": ("Sex education and teen pregnancy campaigns", "Sex education and<br>teen pregnancy campaigns"),
    "aware": ("Low fertility awareness", "Low fertility<br>awareness"),
    "secular": ("Secularisation", None),
    "gender": ("Gender equality at home", "Gender equality<br>at home"),
    "ideal": ("Ideal family size", None),
    "intensive": ("Intensive parenting norms", "Intensive<br>parenting norms"),
    "phones": ("Smartphones", None),
    "apps": ("Dating apps", None),
    "social": ("Social media", None),
    "divide": ("Political divide between young men and women", "Political divide<br>between young<br>men and women"),
    "trap": ("Low-fertility trap", None),
    "urban": ("Urbanisation", None),
    "mort": ("Child mortality decline", None),
    "ageing": ("Population ageing and politics", "Population ageing<br>and politics"),
}
STAGES = ("leavehome", "form", "stable", "sexinact", "afb", "infert")
# Factors whose proposed mechanism runs through other factors: their own marks aren't drawn, only LINKS.
THROUGH_OTHERS = ("planning", "urban", "ratios", "carseat", "pensions", "mort", "intensive", "sexed", "social", "trap", "ageing")
# The conditional rates feed TFR, and partnership formation feeds the first-birth rate.
FIXED = (("form", "c1"), ("c1", "tfr"), ("c2", "tfr"), ("tfr", "ageing"), ("tfr", "trap"))

SUPPORTED, DEFINITION, MIXED, AGAINST, UNTESTED = "supported", "by definition", "mixed", "against", "no study found"
ORDER = (SUPPORTED, DEFINITION, MIXED, AGAINST, UNTESTED)


def doi(name, bare):
    return f"[{name}](https://doi.org/{bare})"


SKIRBEKK = doi("Skirbekk 2004", "10.1353/dem.2004.0028")
NEELS = doi("Neels 2010", "10.1553/populationyearbook2010s77")
STONE11 = doi("Stone 2011", "10.4054/demres.2011.25.20")

# (from, to, evidence, what the sources say, drawn in the graph)
LINKS = [
    ("edu", "afb", SUPPORTED, f"Swedish school cut-off: graduating 11 months later delays first birth by about 5 months ({SKIRBEKK}). Belgium: education accounts for 37–54% of the postponement at 25, but postponement began in every education group ({NEELS}).", True),
    ("edu", "leavehome", SUPPORTED, f"Highly educated Belgian women leave home later ({NEELS}). UK degree holders more often live with parents at 22–24, then outside a family (sharing or alone) into their late twenties ({STONE11}). Both descriptive.", True),
    ("edu", "debt", DEFINITION, "Only students take on student debt.", True),
    ("edu", "men", DEFINITION, "Women's lead in degrees is part of what left-behind means. Women aged 25–34 were ahead of men in all 35 countries with data in 2024 ([left-behind young men](left-behind-young-men.md)).", True),
    ("edu", "femp", UNTESTED, "", True),
    ("edu", "divide", UNTESTED, "", True),
    ("debt", "leavehome", UNTESTED, "The studies found look at marriage, not leaving home.", True),
    ("insecure", "leavehome", SUPPORTED, f"UK men in unemployment, non-permanent or part-time work more often live with their parents, with the gap widening 1998–2008 ({STONE11}). Cross-sectional, men only.", True),
    ("insecure", "income", SUPPORTED, f"Lower wages carry much of the link from casual and fixed-term work to fewer first births in Australia and Germany ({doi('Laß 2025', '10.1215/00703370-12234731')}, abstract).", True),
    ("insecure", "uncert", MIXED, f"US labour-market polarisation prolongs financial uncertainty ({doi('Seltzer 2019', '10.1007/s13524-019-00790-6')}, abstract). Polarisation isn't job insecurity itself.", True),
    ("insecure", "men", DEFINITION, "Young men's worklessness is part of both. Men's NEET rates fell from 2013 in most countries shown on [left-behind young men](left-behind-young-men.md).", True),
    ("men", "leavehome", SUPPORTED, f"UK unemployed, inactive and unqualified men are more often still with their parents by 30 ({STONE11}). Cross-sectional.", True),
    ("men", "divide", UNTESTED, "", True),
    ("price", "leavehome", UNTESTED, "", True),
    ("rent", "leavehome", UNTESTED, "", True),
    ("planning", "price", UNTESTED, "", True),
    ("planning", "rent", UNTESTED, "", True),
    ("urban", "price", UNTESTED, "", True),
    ("urban", "rent", UNTESTED, "", True),
    ("ratios", "childcare", UNTESTED, f"US childcare regulation raises entry barriers for providers, with no price result in the abstract ({doi('Flowers 2025', '10.1007/s11138-025-00693-3')}).", True),
    ("childcare", "femp", UNTESTED, "", True),
    ("provision", "femp", SUPPORTED, f"A review says easier childcare lets women work more, which offsets part of its effect on births ({doi('Pronzato 2017', '10.15185/izawol.382.v2')}).", True),
    ("tax", "femp", SUPPORTED, f"Italy: joint taxation would cut married women's participation ({doi('Colonna 2015', '10.1186/s40173-015-0030-0')}).", True),
    ("mort", "femp", SUPPORTED, f"US child-mortality decline after sulfa drugs raised women's participation by 2.6 points ({doi('Bhalotra 2023', '10.1093/jeea/jvac072')}).", True),
    ("mort", "ideal", UNTESTED, "", True),
    ("pensions", "ideal", UNTESTED, f"Namibian pensions led women to stop having children earlier ({doi('Rossi 2022', '10.1257/pol.20200466')}). That is births, in a high-fertility country; an effect on ideals isn't shown.", True),
    ("carseat", "cost", SUPPORTED, f"US state mandates lowered births only among women with two children below the mandate age, and only in households with a car: about 8,000 fewer births in 2017 ({doi('Nickerson 2024', '10.1086/731812')}, abstract).", True),
    ("intensive", "cost", UNTESTED, f"Theory only: comparison motives raise parental investment ({doi('Mahler 2025', '10.1353/eca.2025.a994511')}, abstract).", True),
    ("contra", "afb", SUPPORTED, f"Swedish teen fertility falls with pill access ({doi('Ragan 2025', '10.1093/ej/ueaf017')}, abstract). In Finland the pill spread alongside postponement, with no causal link established ({doi('Pasila 2011', '10.23979/fypr.45065')}). US state laws giving young single women the pill raised college graduates' age at first marriage ({doi('Goldin 2002', '10.1086/340778')}).", True),
    ("abortion", "afb", MIXED, f"US legalisation was one factor in fewer teen births outside marriage ({doi('Donohue 2009', '10.1093/aler/ahp006')}, abstract). Since 2011 most of the fall in births at 20–24 is fewer pregnancies, not a rising abortion share ([young pregnancies](../background/young-pregnancies.md)).", True),
    ("sexed", "contra", UNTESTED, f"Promoting long-acting contraception in England had small, mostly insignificant effects on teen pregnancy ({doi('Girma 2015', '10.1016/j.socscimed.2015.02.040')}, abstract).", True),
    ("sexed", "afb", AGAINST, f"England's under-18 rates fell no faster than comparators' under its teenage pregnancy strategy ({doi('Baxter 2021', '10.1016/j.socscimed.2021.113685')}). Some evidence that sex-education mandates go with higher teen fertility ({doi('Paton 2020', '10.1002/hec.4021')}, abstract).", False),
    ("aware", "afb", UNTESTED, f"An online tool shifted beliefs about ideal timing, with no birth outcomes ({doi('Daniluk 2014', '10.1093/humrep/deu328')}, abstract).", True),
    ("secular", "ideal", UNTESTED, "", True),
    ("gender", "ideal", MIXED, f"Spanish mothers of one with a very unequal split of housework less often intend a second ({doi('Suero 2023', '10.1186/s41118-023-00182-0')}). In three Nordic countries people with egalitarian attitudes intend fewer ({doi('Begall 2025', '10.1111/padr.12721')}). Intentions, not ideals.", True),
    ("phones", "sexinact", MIXED, "Faster home broadband meant fewer US ninth graders had ever had sex ([Hudson 2026](https://papers.ssrn.com/abstract=6676839), abstract). Broadband, not phones.", True),
    ("phones", "apps", DEFINITION, "Dating apps run on smartphones.", True),
    ("phones", "social", DEFINITION, "Social media is used mostly on smartphones.", True),
    ("social", "divide", UNTESTED, "", True),
    ("social", "ideal", UNTESTED, "", True),
    ("social", "intensive", UNTESTED, "", True),
    ("form", "sexinact", DEFINITION, "Fewer people with a partner means fewer sexually active. The graph shows the other direction, which is the table's mark.", False),
    ("form", "leavehome", MIXED, "Coupling fell alongside a rise in living with parents in Western and Southern Europe, but not in Finland, and the data can't say which came first ([living arrangements](../detail/living-arrangements.md)).", False),
    ("leavehome", "afb", AGAINST, "Countries where women leave home later don't have later first births: r = 0.01 in 2024 ([leaving home](leaving-home.md)).", False),
    ("form", "afb", MIXED, f"Finland: the link between first partnership and first birth weakened cohort by cohort ({doi('Rahnu 2023', '10.1016/j.alcr.2023.100548')}), and most of the first-birth fall since 2010 is among couples ({doi('Hellstrand 2022', '10.1007/s10680-022-09605-8')}). Both abstracts.", True),
    ("afb", "infert", SUPPORTED, f"US women's monthly chance of conceiving is 14% lower at 34–35 and 53% lower at 40–41 than at 30–31 ({doi('Steiner 2016', '10.1016/j.fertnstert.2016.02.028')}).", True),
    ("trap", "ideal", SUPPORTED, f"Urban China: being an only child lowers one's ideal number of children ({doi('Chen 2025', '10.1007/s10680-025-09755-5')}). A feedback.", False),
    ("ageing", "pensions", UNTESTED, "A feedback.", False),
]


def marks():
    """{node: (page link or None, Single -> couple, Couple -> first birth, Second+ mark)}."""
    rows = {}
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 8 or not cells[2] or cells[0] == "Factor" or re.match(r"\d{4}|:?-+", cells[0]):
            continue
        m = re.match(r"\[(.+?)\]\((.+?)\)$", cells[0])
        rows[m[1] if m else cells[0]] = (m[2] if m else None, cells[2], cells[3], cells[7])
    names = {name for name, _ in NODES.values()}
    assert names == set(rows), f"NODES and the factor table differ: {sorted(names ^ set(rows))}"
    return {node: rows[name] for node, (name, _) in NODES.items()}


def edges(m):
    """[(from, to, dashed)]"""
    out = [(a, b, False) for a, b in FIXED]
    for node, (_, *cells) in m.items():
        for target, mark in zip(("form", "c1", "c2"), cells):
            assert mark in ("✓", "?", "✗"), f"{node}: {mark!r}"
            if mark != "✗" and node != "form" and node not in THROUGH_OTHERS:
                out.append((node, target, mark == "?"))
    out += [(a, b, evidence in (MIXED, UNTESTED)) for a, b, evidence, _, drawn in LINKS if drawn]
    pairs = [(a, b) for a, b, _ in out]
    assert len(pairs) == len(set(pairs)), f"drawn twice: {sorted({p for p in pairs if pairs.count(p) > 1})}"
    return out


def page_url(link):
    path = (PAGE.parent / link).resolve().relative_to(REPO / "docs").as_posix()
    return "../" + path.removesuffix(".md") + ".html"


def mermaid(m):
    lines = ["flowchart LR"]
    lines += [f"  {n}[{label or name}]" for n, (name, label) in NODES.items()]
    lines += ["  c1([First-birth cond. ASFR])", "  c2([Second+ cond. ASFR])", "  tfr[[TFR]]", ""]
    lines += [f"  {a} {'-.->' if dashed else '-->'} {b}" for a, b, dashed in edges(m)]
    lines.append("")
    lines += [f'  click {n} "{page_url(link)}" _top' for n, (link, *_) in m.items() if link]
    lines += [
        "",
        "  classDef stage fill:#dbeafe,stroke:#3b82f6,color:#111",
        "  classDef rate fill:#fde68a,stroke:#d97706,color:#111",
        "  classDef out fill:#fecaca,stroke:#dc2626,color:#111",
        f"  class {','.join(STAGES)} stage",
        "  class c1,c2 rate",
        "  class tfr,ageing,trap out",
    ]
    return "\n".join(lines)


def table():
    rows = ["| From | To | Evidence | What the sources say |", "|---|---|---|---|"]
    for a, b, evidence, note, _ in sorted(LINKS, key=lambda r: ORDER.index(r[2])):
        rows.append(f"| {NODES[a][0]} | {NODES[b][0]} | {evidence} | {note} |")
    return "\n".join(rows)


def put_between(path, start, end, body):
    text = path.read_text(encoding="utf-8")
    i = text.index(start) + len(start)
    j = text.index(end, i)
    path.write_text(f"{text[:i]}\n{body}\n{text[j:]}", encoding="utf-8")


def main():
    m = marks()
    put_between(GRAPH, '<pre class="mermaid">', "</pre>", mermaid(m))
    put_between(PAGE, START, END, f"\n{table()}\n")
    dashed = sum(d for *_, d in edges(m))
    print(f"{len(NODES)} factors, {len(edges(m))} arrows ({dashed} dashed), {len(LINKS)} links between factors")


if __name__ == "__main__":
    main()
