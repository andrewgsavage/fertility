"""Box and arrow diagram on docs/steps/index.md, one drawing per age group.

An arrow is drawn only where there is data, coloured by whether the change since about 2010 acts to reduce births (orange) or
raise them (blue), and labelled with its direction. A place counts as fallen or
risen if its ratio (value now / value around 2010) is more than 5% from 1. The arrow takes that direction if more than half
the places moved that way and none the other way. It is steady if more than half are within 5% and the rest do not move in
opposite directions, and mixed otherwise. Dashed arrows, drawn at every age, are
influences on forming a couple, not steps.

Inputs: analysis/HFD/outputs/family_transitions_boxes.csv (family_transition_boxes.py), analysis/ACS/outputs/acs_births_by_union.csv.
Outputs: analysis/HFD/outputs/family_steps.html, family_steps.csv.
"""

import pandas as pd

from common.paths import outputs_dir

OUT = outputs_dir("HFD")
AGES = ["Under 25", "25–29", "30–34", "35–39"]
YOUNG = {"<25", "18–24", "20–24"}  # the youngest band differs between sources
COLORS = {"fewer": "#d9703c", "more": "#4a90c8", "steady": "#8a8a8a", "mixed": "#8a7fd0"}
UNCLEAR = {"Education"}  # steps whose effect on births differs between countries
MORE_IS_FEWER = {"Wants no children"}  # steps where a rise acts to reduce births
# step: diagram and measure in the boxes file, rows left out, path, label x and y, label anchor
STEPS = {
    "Goes out": ("school_to_couple", "Socialising", ["US, parties", "US, seeing friends"], "M92,60 V126", 102, 98, "start"),
    "Dates": ("school_to_couple", "Dating", [], "M257,60 V126", 267, 98, "start"),
    "Wants to marry": ("school_to_couple", "Desire to marry", [], "M422,60 V126", 432, 98, "start"),
    "Wants children": ("school_to_birth", "Desire for children", [], "M587,60 V126", 597, 98, "start"),
    "Sees friends": ("socialising", "Time with friends or socialising", ["United States, no partner", "Canada, no partner"],
                     "M100,393 H151", 124, 384, "middle"),
    "Education": ("education", "High education", [], "M100,443 H151", 124, 434, "middle"),
    "In a couple": ("couple", "Share of women in a couple", ["Median"], "M100,345 H286", 192, 336, "middle"),
    "First birth, in a couple": ("first_birth", "% with a child ÷ % in a couple", ["Median"], "M415,345 H474", 449, 336, "middle"),
    "Birth outside a couple": (None, None, [], "M65,318 C65,222 523,222 523,314", 294, 238, "middle"),
    "Second birth": ("birth_rates", "Second-birth rate", [], "M568,345 H601", 585, 336, "middle"),
    "Wants no children": ("childless_desires", "Want no children", [], "M220,495 V541", 230, 522, "start"),
}


def one(ratio):
    return "fell" if ratio < 0.95 else "rose" if ratio > 1.05 else "steady"


def effect(step, change):
    """What the change does to births: a key of COLORS."""
    if change not in ("fell", "rose"):
        return change
    if step in UNCLEAR:
        return "mixed"
    return "fewer" if (change == "rose") == (step in MORE_IS_FEWER) else "more"


def direction(ratios):
    ways = [one(r) for r in ratios]
    if {"fell", "rose"} <= set(ways):
        return "mixed"
    top = max(set(ways), key=ways.count)
    return top if ways.count(top) > len(ways) / 2 else "mixed"


def outside_couples():
    """US births per woman not in a couple, 2022-2024 / 2009-2011."""
    d = pd.read_csv(outputs_dir("ACS") / "acs_births_by_union.csv")
    out = {}
    for age, (lo, hi) in zip(AGES, [(20, 24), (25, 29), (30, 34), (35, 39)]):
        g = d[d.age.between(lo, hi)].groupby("year")[["women", "coupled", "births_uncoupled"]].sum()
        rate = g.births_uncoupled / (g.women - g.coupled)
        out[age] = {"United States": rate[rate.index.isin([2022, 2023, 2024])].mean() / rate[rate.index.isin([2009, 2010, 2011])].mean()}
    return out


def changes():
    b = pd.read_csv(OUT / "family_transitions_boxes.csv").dropna(subset=["ratio"])
    b["age"] = b.age.where(~b.age.isin(YOUNG), AGES[0])
    rows = []
    for step, (diagram, measure, skip, *_) in STEPS.items():
        if diagram:
            d = b[(b.diagram == diagram) & (b.measure == measure) & ~b.row.isin(skip)]
            by_age = {a: dict(zip(g.row, g.ratio)) for a, g in d.groupby("age")}
        else:
            by_age = outside_couples()
        for age in AGES:
            if places := by_age.get(age):
                rows.append((step, age, direction(places.values()),
                             "; ".join(f"{p.split(', ages')[0]}: {one(r)}" for p, r in places.items())))
    return pd.DataFrame(rows, columns=["step", "age", "change", "places"])


def box(x, y, w, h, title, sub=None, href=None):
    """Outline and text in the page's text colour, set here because currentColor is the link colour inside a link."""
    ink = "var(--color-foreground-primary)"
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="var(--color-background-primary)" '
           f'stroke="{ink}" stroke-width="1.5"/>')
    out += f'<text x="{x + w / 2:g}" y="{y + h / 2 + (-3 if sub else 5):g}" font-size="14" text-anchor="middle" fill="{ink}">{title}</text>'
    if sub:
        out += f'<text x="{x + w / 2:g}" y="{y + h / 2 + 14:g}" font-size="12" text-anchor="middle" fill="{ink}">{sub}</text>'
    return f'<a href="{href}">{out}</a>\n' if href else out + "\n"


def drawing(i, age, d):
    said = ", ".join(f"{r.step}: {r.change}" for r in d.itertuples())
    out = (f'<svg viewBox="0 0 680 585" role="img" aria-label="Women now aged {age.lower()}. {said}" style="width: 100%; '
           'max-width: 760px; display: block; margin: 0.5em auto; color: var(--color-foreground-primary);">\n<defs>\n')
    for k, c in {**COLORS, "may": "currentColor"}.items():
        out += (f'<marker id="steps-{i}-{k}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4.5" markerHeight="4.5" '
                f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>\n')
    out += '</defs>\n<g fill="currentColor" font-size="12"><text x="15" y="15" font-size="17" font-weight="bold">When they were at school</text>'
    out += '<text x="15" y="212" font-size="17" font-weight="bold">As adults</text><text x="415" y="487" text-anchor="end">No children yet</text></g>\n'
    out += '<rect x="15" y="285" width="410" height="210" rx="6" fill="none" stroke="currentColor" stroke-dasharray="5 4"/>\n'
    out += box(20, 24, 640, 36, "School pupil", href="school.html")
    for x, t in ((20, "Goes out"), (185, "Dates"), (350, "Wants to marry"), (515, "Wants children")):
        out += box(x, 130, 145, 44, t)
    out += box(30, 318, 70, 150, "Single") + box(290, 318, 125, 150, "In a couple", "married or cohabiting", "couples.html")
    out += box(478, 318, 90, 54, "First birth", href="births.html") + box(605, 318, 65, 54, "Second")
    out += box(155, 375, 95, 36, "Sees friends", href="socialising.html")
    out += box(155, 425, 95, 36, "Education", href="education.html")
    out += box(140, 545, 160, 36, "Wants no children", href="childless.html")
    for y in (393, 443):
        out += (f'<path d="M250,{y} H286" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="6 4" '
                f'marker-end="url(#steps-{i}-may)"/>\n')
    for r in d.itertuples():
        path, x, y, anchor = STEPS[r.step][3:]
        on_births = effect(r.step, r.change)
        out += (f'<g><title>{r.step}. {r.places.replace("; ", chr(10))}</title><path d="{path}" fill="none" stroke="{COLORS[on_births]}" '
                f'stroke-width="3" marker-end="url(#steps-{i}-{on_births})"/><text x="{x}" y="{y}" font-size="12" '
                f'text-anchor="{anchor}" fill="currentColor">{r.change}</text></g>\n')
    return out + "</svg>\n"


def main():
    d = changes()
    d.to_csv(OUT / "family_steps.csv", index=False, lineterminator="\n")
    html = '<div class="diagram-ages">\n<span>Women now aged</span>\n'
    for i, age in enumerate(AGES):
        html += (f'<input type="radio" name="steps-age" id="steps-age-{i}"{" checked" if i == 0 else ""}>'
                 f'<label for="steps-age-{i}">{age}</label>\n')
    key = {"fewer": "Acts to reduce births", "more": "Acts to raise births", "steady": "Steady", "mixed": "Mixed or unclear"}
    html += '<div class="key">' + "".join(f'<span><i style="background: {COLORS[k]}"></i>{t}</span>' for k, t in key.items())
    html += "<span>Dashed: may affect the step</span><span>No arrow: no data</span></div>\n"
    for i, age in enumerate(AGES):
        html += f'<div class="age age-{i}">\n{drawing(i, age, d[d.age == age])}</div>\n'
    (OUT / "family_steps.html").write_text(html + "</div>\n", encoding="utf-8", newline="\n")
    print(d.to_string())


if __name__ == "__main__":
    main()
