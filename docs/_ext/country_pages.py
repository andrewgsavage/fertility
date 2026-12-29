"""Fill a country page with every chart, table row and note in the docs that covers the country.

    ```{country-data} ITA
    ```

in docs/country-data/<name>.md is replaced, before the page is parsed, by:

1. "National statistics": the charts in analysis/NSO/outputs/countries/ (ITA.csv, ITA.yaml; drawn by
   analysis/NSO/scripts/country_nso.py).
2. One section per docs section and page, in navigation order, with each tab-set whose charts cover
   the country: the charts opened on that country (?country=ITA, see common/country_views.py), the
   country's rows of the Data tab, and the Notes tab. A chart used on several pages appears once.

So a chart or table added to any other docs page reaches the country pages on the next build. A new
country needs only a page with the directive.
"""

import csv
import hashlib
import posixpath
import re
from pathlib import Path

import yaml

from common.check import CHART_RE, blocks
from common.countries import COUNTRIES, find, leading, name
from common.country_views import views

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
NSO = REPO / "analysis" / "NSO" / "outputs" / "countries"
DIRECTIVE = re.compile(r"^```\{country-data\}\s*(\w+)\s*\n```\s*$", re.M)
IFRAME = re.compile(r"<iframe\b[^>]*>\s*</iframe>")
SRC = re.compile(r'src="(?:\.\./)*_static/([\w-]+)/([^"?#]+\.html)[^"]*"')
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
LINK = re.compile(r"(\]\()([^)\s]+)(\))")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
# Pages whose charts are repeats or leftovers come last, so another page's copy is used first.
LAST = ("detail/more-coupling-charts", "detail/more-education-charts")


def page_isos():
    """{docname: ISO3} for the pages with the directive."""
    out = {}
    for page in sorted((DOCS / "country-data").glob("*.md")):
        m = DIRECTIVE.search(page.read_text(encoding="utf-8"))
        if m:
            if m.group(1) not in COUNTRIES:
                raise ValueError(f"{page.name}: unknown country {m.group(1)}")
            out[f"country-data/{page.stem}"] = m.group(1)
    return out


def chart_path(folder, file):
    for out in (REPO / "analysis").glob("*/outputs"):
        if out.parent.name.lower() == folder and (out / file).exists():
            return out / file
    return None


# --- reading the other pages ------------------------------------------------------------------

def _toctree(doc):
    """Pages in navigation order, depth first."""
    path = DOCS / f"{doc}.md"
    if not path.exists():
        return
    yield doc
    for m in re.finditer(r"^(`{3,}|:{3,})\{toctree\}\s*\n(.*?)^\1\s*$", path.read_text(encoding="utf-8"), re.M | re.S):
        for line in m.group(2).splitlines():
            line = line.strip()
            if line and not line.startswith(":"):
                target = re.sub(r".*<(.*)>", r"\1", line)
                yield from _toctree(posixpath.normpath(posixpath.join(posixpath.dirname(doc), target)))


def _pages():
    order = list(dict.fromkeys(_toctree("index")))
    rest = sorted(p.relative_to(DOCS).with_suffix("").as_posix() for p in DOCS.rglob("*.md") if "_build" not in p.parts)
    order += [d for d in rest if d not in order]
    order = [d for d in order if not d.startswith("country-data/")]
    return [d for d in order if d not in LAST] + [d for d in order if d in LAST]


def _unfenced(lines):
    """Whether each line is outside ``` fences."""
    out, fence = [], None
    for line in lines:
        m = re.match(r"^(`{3,})", line)
        out.append(fence is None and not m)
        if m and fence is None:
            fence = m.group(1)
        elif fence and line.strip() == fence:
            fence = None
    return out


def _tabs(found, start, end):
    """[(title, start, end)] of the innermost tab-items in a tab-set, nested titles joined."""
    items = sorted((s, e, t) for n, t, s, e in found if n == "tab-item" and start < s and e < end)
    out = []
    for s, e, t in items:
        if any(s < s2 and e2 < e for s2, e2, _ in items):
            continue
        parents = [t2 for s2, e2, t2 in items if s2 < s and e < e2]
        out.append((": ".join([*parents, t]), s, e))
    return out


def _read_page(doc):
    """(page title, [unit]): a unit is one tab-set with charts, or one chart outside any."""
    text = (DOCS / f"{doc}.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    plain = _unfenced(lines)
    heads = [(i, HEADING.match(line).group(2)) for i, line in enumerate(lines) if plain[i] and HEADING.match(line)]
    title = heads[0][1] if heads else doc
    found = blocks(lines)
    sets = [(s, e) for n, _, s, e in found if n == "tab-set"]
    outer = sorted((s, e) for s, e in sets if not any(s2 < s and e < e2 for s2, e2 in sets))
    labels = set(re.findall(r"^\(([\w-]+)\)=\s*$", text, re.M))

    def section(i):
        before = [h for h in heads if h[0] < i]
        return before[-1][1] if before else title

    def charts(s, e):
        out = []
        for tag in IFRAME.findall("\n".join(lines[s:e + 1])):
            m = SRC.search(tag)
            if m:
                out.append((m.group(1), m.group(2), tag))
        return out

    units = []
    for s, e in outer:
        unit = {"line": s, "head": section(s), "charts": [], "data": [], "notes": []}
        for tab, ts, te in _tabs(found, s, e):
            body = "\n".join(lines[ts + 1:te]).strip()
            if CHART_RE.search(body):
                unit["charts"].append((tab, charts(ts, te)))
            elif tab.lower().split(": ")[-1].startswith("note"):
                unit["notes"].append(body)
            if re.search(r"^\s*\|.*\|\s*$", body, re.M):
                unit["data"].append(body)
        units.append(unit)
    for i, line in enumerate(lines):
        if IFRAME.search(line) and not any(s <= i <= e for s, e in outer):
            after = next((h[0] for h in heads if h[0] > i), len(lines))
            note = re.search(r"^(`{3,}|:{3,})\{note\}.*?^\1\s*$", "\n".join(lines[i:after]), re.M | re.S)
            units.append({"line": i, "head": section(i), "charts": [("Chart", charts(i, i))], "data": [],
                          "notes": [note.group(0)] if note else []})
    units.sort(key=lambda u: u["line"])
    return title, [u for u in units if any(c for _, c in u["charts"])], labels


# --- writing the country's version --------------------------------------------------------------

def _relink(text, doc, labels):
    """Links written for docs/<doc>.md, rewritten for a page in docs/country-data/."""
    def fix(m):
        url = m.group(2)
        if re.match(r"[a-z]+:|/", url) or (url.startswith("#") and url[1:] in labels):
            return m.group(0)
        if url.startswith("#"):
            url = posixpath.basename(doc) + ".md" + url
        path = posixpath.normpath(posixpath.join(posixpath.dirname(doc) or ".", url))
        return m.group(1) + posixpath.relpath(path, "country-data") + m.group(3)
    return LINK.sub(fix, text)


def _split_row(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _tables(body, iso, whole):
    """The country's part of each table in a Data tab, with the bold label above it."""
    out, lines, i = [], body.splitlines(), 0
    while i < len(lines):
        if not (TABLE_ROW.match(lines[i]) and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1])):
            i += 1
            continue
        start = i
        while i < len(lines) and TABLE_ROW.match(lines[i]):
            i += 1
        rows = lines[start:i]
        label = next((x.strip() for x in reversed(lines[:start]) if x.strip()), "")
        label = label if re.match(r"^\*\*.*\*\*", label) else ""
        header, body_rows = _split_row(rows[0]), rows[2:]
        cols = [k for k, h in enumerate(header) if leading(h) == iso]
        others = [k for k, h in enumerate(header) if leading(h) not in (None, iso)]
        mine, last, named = [], None, False
        for row in body_rows:
            cells = _split_row(row)
            first = next((leading(c) for c in cells[:2] if leading(c)), None)
            if first:
                named, last = True, first
            elif cells[0]:
                last = None  # a row about something else, e.g. a median
            if last == iso:
                mine.append(row)
        if mine:
            part = rows[:2] + mine
        elif cols and others:
            keep = [k for k in range(len(header)) if k not in others]
            part = ["| " + " | ".join(c[k] for k in keep if k < len(c)) + " |" for c in map(_split_row, rows)]
        elif not named and not others and (find(label) == {iso} or whole and not find(label) - {iso}):
            part = rows
        else:
            continue
        out.append((label + "\n\n" if label else "") + "\n".join(part))
    return out


def _iframe(folder, file, tag, view, iso):
    if view["m"] == "panels":
        size = f"height: {view['h'] + 10}px;"
    else:
        style = re.search(r'style="([^"]*)"', tag)
        style = style.group(1) if style else ""
        size = " ".join(f"{k}: {v.strip()};" for k, v in re.findall(
            r"(?<![\w-])(height|min-height|max-height|aspect-ratio)\s*:\s*([^;]+)", style))
        height = re.search(r'\bheight="(\d+)', tag)
        size = size or f"height: {height.group(1) if height else 600}px;"
    return (f'<iframe src="../_static/{folder}/{file}?country={iso}" style="width: 100%; {size} display: block; '
            f'border: 1px solid var(--color-background-border);" loading="lazy"></iframe>')


def _tab(title, body):
    return f":::::{{tab-item}} {title}\n{body}\n:::::\n"


def _tab_set(tabs):
    return "::::::{tab-set}\n\n" + "\n".join(_tab(t, b) for t, b in tabs) + "\n::::::\n"


def _raw(html):
    return "```{raw} html\n" + html + "\n```"


def _unit(unit, doc, title, labels, iso, used):
    tabs, modes = [], []
    for tab, charts in unit["charts"]:
        frames = []
        for folder, file, tag in charts:
            path = chart_path(folder, file)
            view = views(path).get(iso) if path and (folder, file) not in used else None
            if view:
                used.add((folder, file))
                modes.append(view["m"])
                frames.append(_iframe(folder, file, tag, view, iso))
        if frames:
            tabs.append((tab, _raw("\n".join(frames))))
    if not tabs:
        return ""
    # A table that names no country belongs here only if every chart beside it is this country's.
    every = [views(p).get(iso, {}).get("m") for _, charts in unit["charts"] for folder, file, _ in charts
             if (p := chart_path(folder, file))]
    data = [t for body in unit["data"] for t in _tables(body, iso, all(m == "whole" for m in every))]
    if data:
        tabs.append(("Data", _relink("\n\n".join(data), doc, labels)))
    notes = [_relink(n, doc, labels) for n in dict.fromkeys(unit["notes"])]
    where = "All countries" if set(modes) - {"whole"} else "Findings"
    notes.append(f"{where}: [{title}]({posixpath.relpath(doc, 'country-data')}.md).")
    tabs.append(("Notes", "\n\n".join(notes)))
    return _tab_set(tabs)


def _nso(iso):
    """The national statistics section, or "" without data for the country."""
    meta_file, data_file = NSO / f"{iso}.yaml", NSO / f"{iso}.csv"
    if not (meta_file.exists() and data_file.exists()):
        return ""
    meta = yaml.safe_load(meta_file.read_text(encoding="utf-8"))
    with open(data_file, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    tabs, tables, notes = [], [], []
    for key, ind in meta["indicators"].items():
        if not (NSO / f"{iso}_{key}.html").exists():
            continue
        tabs.append((ind["tab"], _raw(
            f'<iframe src="../_static/nso/countries/{iso}_{key}.html" style="width: 100%; height: 460px; '
            'display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>')))
        mine = [r for r in rows if r["indicator"] == key]
        groups = list(dict.fromkeys(r["group"] for r in mine))
        value = {(r["group"], int(r["year"])): float(r["value"]) for r in mine}
        years = sorted({y for _, y in value})
        shown = [y for y in years if y % 5 == 0 or y >= years[-1] - 2]
        digits = ind.get("decimals", 1)
        head = [ind["title"]] if groups == [""] else groups
        tables.append(f"**{ind['title']}**\n\n| Year | " + " | ".join(head) + " |\n|---|" + "--:|" * len(groups) + "\n"
                      + "\n".join(f"| {y} | " + " | ".join(
                          f"{value[g, y]:,.{digits}f}" if (g, y) in value else "–" for g in groups) + " |"
                          for y in shown))
        notes.append(f"{ind['title']}: {ind['note'].strip()}")
    if not tabs:
        return ""
    tabs.append(("Data", "\n\n".join(tables)))
    tabs.append(("Notes", "```{note}\n" + "\n\n".join(notes) + "\n```"))
    return f"## National statistics: {meta['office']}\n\n" + _tab_set(tabs)


class Library:
    """Every chart unit in the docs, read once per build."""

    def __init__(self):
        self.pages = [(doc, *_read_page(doc)) for doc in _pages()]
        # (label)= targets work from any page; heading slugs need their page's path.
        self.labels = set().union(*(labels for *_, labels in self.pages))
        self.titles = {}
        for doc in {posixpath.dirname(d) for d, *_ in self.pages} - {""}:
            index = DOCS / doc / "index.md"
            m = index.exists() and re.search(r"^#\s+(.*)$", index.read_text(encoding="utf-8"), re.M)
            self.titles[doc] = m.group(1) if m else {"owid": "Our World in Data"}.get(doc, doc.capitalize())

    def markdown(self, iso):
        out, used, section = [_nso(iso)], set(), None
        for doc, title, units, _ in self.pages:
            parts = []
            for unit in units:
                body = _unit(unit, doc, title, self.labels, iso, used)
                if body:
                    head = f"#### {unit['head']}\n\n" if unit["head"] != title else ""
                    parts.append(head + body)
            if not parts:
                continue
            here = posixpath.dirname(doc)
            if here != section:
                section = here
                out.append(f"## {self.titles.get(here, here)}")
            out.append(f"### {title}")
            out.extend(parts)
        return "\n\n".join(p for p in out if p)


# --- Sphinx -------------------------------------------------------------------------------------

def _library(app):
    if not hasattr(app, "_country_library"):
        app._country_library = Library()
    return app._country_library


def _source_read(app, docname, source):
    m = DIRECTIVE.search(source[0])
    if m and docname.startswith("country-data/"):
        source[0] = DIRECTIVE.sub(lambda m: _library(app).markdown(m.group(1)), source[0])


def _digest(app, iso):
    return hashlib.sha1(_library(app).markdown(iso).encode()).hexdigest()


def _outdated(app, env, added, changed, removed):
    """Rebuild a country page when a chart, table or note it draws on has changed."""
    old, new = getattr(env, "country_digests", {}), {}
    for doc, iso in page_isos().items():
        new[doc] = _digest(app, iso)
    env.country_digests = new
    return [d for d in new if old.get(d) != new[d] and d in env.found_docs]


def setup(app):
    app.connect("env-get-outdated", _outdated)
    # Before ai_pages reads the source, though either order works: the directive holds no AI warning.
    app.connect("source-read", _source_read, priority=400)
    return {"version": "1", "parallel_read_safe": True}


if __name__ == "__main__":
    import sys
    print(Library().markdown(sys.argv[1]))
