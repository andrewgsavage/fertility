"""One country's view of any chart in analysis/*/outputs, worked out from the chart itself.

views(path, isos) reads a chart's HTML and says, for each country it covers, how to show only or
mainly that country. docs/conf.py writes the result into the served copy of the chart, and
docs/_static/country-view.js applies it when the chart is loaded with ?country=<ISO3>. Nothing is
listed per chart, so a new chart is covered as soon as a docs page embeds it.

What a chart can be, in the order tried:
  profile  a page with its own country picker, set through its #ISO3 hash
  matrix   the country-comparison matrix: only the country's column
  series   a trend-arrow chart (common/trend_arrows.py): the other countries turn grey
  menu     a dropdown with the country in it: opens on the country
  panels   a panel, or several, per country: only the country's
  mark     a line, bar or point per country: the others fade
  whole    a chart about this country alone
"""

import functools
import json
import re

from common.countries import CODES, find, leading, plain

# Sources that cover one country, for their charts that name none.
SOURCE_COUNTRY = {"ONS": "GBR", "ACS": "USA", "CPS": "USA", "GSS": "USA", "HCMST": "USA", "NCHS": "USA"}
# Words in file names that mean a country, besides its name: fertility_by_education_us.html.
FILE_WORDS = {"us": "USA", "uk": "GBR", "ew": "GBR", "england": "GBR", "jpn": "JPN", "kor": "KOR", "nsfg": "USA"}
PAGE_HEIGHT = 440  # px, one row of a country's panels
_DEC = json.JSONDecoder()


def chart_figure(html):
    """(data, layout) of the page's first Plotly.newPlot call, or None."""
    i = html.find("Plotly.newPlot(")
    if i < 0:
        return None
    try:
        data, j = _DEC.raw_decode(html, html.index("[", i))
        layout, _ = _DEC.raw_decode(html, html.index("{", j))
    except ValueError:
        return None
    return data, layout


def _cells(value):
    """The strings of a list-valued trace attribute, one tuple per point."""
    if not isinstance(value, list):
        return []
    return [tuple(c for c in (v if isinstance(v, list) else [v]) if isinstance(c, str)) for v in value]


def trace_country(trace):
    """The one country a whole trace is about, or None."""
    group = (trace.get("legendgrouptitle") or {}).get("text", "")
    for text in (trace.get("name"), trace.get("legendgroup"), group):
        if text:
            found = {leading(text)} - {None} or find(re.sub(r"\([^)]*\)", "", plain(text)))
            if len(found) == 1:
                return next(iter(found))
    if leading(trace.get("hovertemplate") or ""):
        return leading(trace["hovertemplate"])
    for key in ("hovertext", "text"):
        value = trace.get(key)
        if isinstance(value, str):
            value = [value]
        if isinstance(value, list) and value:
            found = {leading(v) for v in value if v}
            if len(found) == 1 and len(value) > 1:
                return next(iter(found))
    return None


def _line_countries(data):
    """trace_country of every trace. A nameless line drawn after a country's trace, in its legend
    group, is that country's too: trend lines and gaps bridged with dashes are drawn that way."""
    out, last = [], None
    for t in data:
        iso = trace_country(t)
        if iso is None and last and not t.get("name") and t.get("hoverinfo") == "skip" \
                and t.get("legendgroup") == last[1] and t.get("xaxis") == last[2]:
            iso = last[0]
        last = (iso, t.get("legendgroup"), t.get("xaxis")) if iso else None
        out.append(iso)
    return out


def point_countries(trace):
    """The country of each point ([ISO3 or None, ...]) when a trace has several, else None."""
    if trace.get("type") == "box":  # its points can't be marked one by one
        return None
    best = None
    for key in ("y", "x", "customdata", "hovertext", "text"):
        cells = _cells(trace.get(key))
        if not cells:
            continue
        got = [next((leading(c) for c in row if leading(c)), None) for row in cells]
        # Bare codes ("IT", "NO") count only where most labels are codes.
        coded = [next((CODES[c] for c in row if c in CODES), None) for row in cells]
        if sum(c is not None for c in coded) > max(2, 0.6 * len(cells)) and not any(got):
            got = coded
        if len(set(got) - {None}) >= 1 and (best is None or sum(map(bool, got)) > sum(map(bool, best))):
            best = got
    return best


# --- panels -----------------------------------------------------------------------------------

def _axis(ref, letter):
    """Layout key of an axis reference: "x3" -> "xaxis3"."""
    return f"{letter}axis{(ref or letter)[1:]}"


def _domain(layout, key):
    ax = layout.get(key, {})
    if ax.get("overlaying") and "domain" not in ax:
        ax = layout.get(_axis(ax["overlaying"], key[0]), {})
    return ax.get("domain", [0.0, 1.0])


def _subplots(data, layout):
    """{(x axis key, y axis key): (x0, x1, y0, y1)} for every pair a trace is drawn on."""
    pairs = {}
    for t in data:
        if t.get("type") in ("choropleth", "choroplethmap", "choroplethmapbox", "pie", "table"):
            continue
        x, y = _axis(t.get("xaxis"), "x"), _axis(t.get("yaxis"), "y")
        pairs[x, y] = (*_domain(layout, x), *_domain(layout, y))
    return pairs


def _paper(ann, layout):
    """An annotation's position on the page (0-1), or None if it is placed in data units."""
    out = []
    for letter in "xy":
        ref, v = ann.get(f"{letter}ref", "paper"), ann.get(letter)
        if not isinstance(v, (int, float)):
            return None
        if ref.endswith(" domain"):
            lo, hi = _domain(layout, _axis(ref.split()[0], letter))
            v = lo + v * (hi - lo)
        elif ref != "paper":
            return None
        out.append(v)
    return tuple(out)


def _panel_owners(data, layout):
    """({subplot: (country, title)}, subplots) for charts with panels titled by country."""
    subs = _subplots(data, layout)
    titles = []
    for a in layout.get("annotations", []):
        pos = _paper(a, layout)
        iso = leading(a.get("text", ""))
        if pos and iso and len(plain(a["text"])) < 70:
            titles.append((*pos, iso, a))
    owners = {}
    if titles and len(subs) > 1:
        for key, (x0, x1, y0, y1) in subs.items():
            mid_x, mid_y = (x0 + x1) / 2, (y0 + y1) / 2
            above = [t for t in titles if t[1] > mid_y]
            if not above:
                continue
            row_y = min(t[1] for t in above)
            row = [t for t in above if t[1] - row_y < 0.02]
            left = [t for t in row if t[3].get("xanchor") == "left"]
            if left:
                # A label at the left of a run of panels owns those up to the next label.
                before = [t for t in left if t[0] <= x1]
                pick = max(before, key=lambda t: t[0]) if before else None
            else:
                pick = min(row, key=lambda t: abs(t[0] - mid_x))
            if pick:
                owners[key] = (pick[2], pick[3])
        # A heading over the whole figure that starts with a country isn't a panel title.
        if len({o[0] for o in owners.values()}) == 1 and len(titles) == 1:
            owners = {}
    if not owners and len(subs) > 1:
        # Rows of a timeline: the country's name is one of the panel's bold y categories.
        for key in subs:
            cats = layout.get(key[1], {}).get("categoryarray") or []
            named = {leading(c) for c in cats if isinstance(c, str)} - {None}
            if len(named) == 1:
                owners[key] = (named.pop(), None)
    return owners, subs


def _packed(boxes):
    """{panel box: its box once the other countries' panels are gone}, filling the figure."""
    xs, ys = sorted({b[:2] for b in boxes}), sorted({b[2:] for b in boxes}, reverse=True)
    apart = (any(b[0] - a[1] > a[1] - a[0] for a, b in zip(xs, xs[1:]))
             or any(a[0] - b[1] > a[1] - a[0] for a, b in zip(ys, ys[1:])))
    if not apart:  # neighbours: stretch them, keeping the spacing
        x0, x1 = xs[0][0], max(b[1] for b in xs)
        y0, y1 = min(b[0] for b in ys), max(b[1] for b in ys)
        sx, sy = (x1 - x0) or 1, (y1 - y0) or 1
        return {b: ((b[0] - x0) / sx, (b[1] - x0) / sx, (b[2] - y0) / sy, (b[3] - y0) / sy) for b in boxes}
    if len(boxes) == len(xs) * len(ys):
        cells = {b: (ys.index(b[2:]), xs.index(b[:2])) for b in boxes}
    else:
        order = sorted(boxes, key=lambda b: (-b[3], b[0]))
        across = 2 if len(boxes) in (2, 4) else 3
        cells = {b: divmod(i, across) for i, b in enumerate(order)}
    rows, cols = (max(c[k] for c in cells.values()) + 1 for k in (0, 1))
    w, h = 1 / (cols + 0.18 * (cols - 1)), 1 / (rows + 0.35 * (rows - 1))
    return {b: (c * w * 1.18, c * w * 1.18 + w, 1 - r * h * 1.35 - h, 1 - r * h * 1.35) for b, (r, c) in cells.items()}


def _panels_view(iso, data, layout, owners, subs):
    keep = {k: subs[k] for k, (own, _) in owners.items() if own == iso}
    if not keep:
        return None
    by1 = max(b[3] for b in keep.values())
    place = _packed(set(keep.values()))
    axes, domains = set(), {}
    for (x, y), box in keep.items():
        axes |= {x, y}
        x0, x1, y0, y1 = place[box]
        domains[x], domains[y] = [round(x0, 4), round(x1, 4)], [round(y0, 4), round(y1, 4)]
    traces = [i for i, t in enumerate(data)
              if (_axis(t.get("xaxis"), "x"), _axis(t.get("yaxis"), "y")) in keep]
    # Legend-only stubs drawn on a panel that goes.
    stubs = [i for i, t in enumerate(data) if i not in traces and t.get("x") in ([None], []) and t.get("y") in ([None], [])
             and trace_country(t) in (None, iso)]
    refs = {k[0] + k[5:] for k in axes}

    kept_ann, headers = [], []
    for i, a in enumerate(layout.get("annotations", [])):
        xr, yr = a.get("xref", "paper"), a.get("yref", "paper")
        if _paper(a, layout) is None:
            if {r.split()[0] for r in (xr, yr) if r != "paper"} <= refs:
                kept_ann.append(i)
        elif leading(a.get("text", "")) is None:
            headers.append((*_paper(a, layout), a))
    extra = []
    own_titles = {plain(t["text"]) for own, t in owners.values() if own == iso and t}
    for key, (x0, x1, y0, y1) in keep.items():
        title = owners[key][1]
        lines = []
        # The country's own name is the page's title, so show a panel title only if it says more.
        if title is not None and (len(own_titles) > 1 or len(find(title["text"])) and
                                  re.search(r"[,:(]", plain(title["text"]))):
            lines.append(title["text"])
        # A column header may sit only over the figure's top row, or over this panel.
        over = [h for h in headers if h[1] > (y0 + y1) / 2 and x0 <= h[0] <= x1
                and h[2].get("xanchor", "center") in ("center", "auto") and len(plain(h[2]["text"])) < 50]
        top = y1 >= by1 - 1e-6
        if over:
            h = min(over, key=lambda h: h[1])
            if top or h[1] - y1 < 0.05:
                lines.append(h[2]["text"])
        if lines and key[1] in domains:
            dx, dy = domains[key[0]], domains[key[1]]
            extra.append({"text": "<br>".join(dict.fromkeys(lines)), "x": round(sum(dx) / 2, 4), "y": dy[1],
                          "xref": "paper", "yref": "paper", "xanchor": "center", "yanchor": "bottom",
                          "showarrow": False, "font": {"size": 12}})
    # Panels that share both axes keys with an overlay would repeat the header.
    seen, uniq = set(), []
    for e in extra:
        if (e["x"], e["y"]) not in seen:
            seen.add((e["x"], e["y"]))
            uniq.append(e)
    rows = len({b[2:] for b in place.values()})
    short = layout.get(next(iter(keep))[1], {}).get("categoryarray")
    unit = 260 if short else PAGE_HEIGHT if rows == 1 else 300
    return {"m": "panels", "tr": traces, "stubs": stubs, "dom": domains, "ann": kept_ann, "extra": uniq,
            "h": unit * rows + (0 if rows == 1 else 100)}


# --- one chart --------------------------------------------------------------------------------

def _menu_view(iso, layout):
    menus = {}
    for i, menu in enumerate(layout.get("updatemenus", [])):
        hits = [j for j, b in enumerate(menu.get("buttons", [])) if leading(b.get("label", "")) == iso]
        if hits:
            menus[i] = hits
    return {"m": "menu", "menus": menus} if menus else None


def _mark_view(iso, owners, points, layout):
    own = [i for i, c in enumerate(owners) if c == iso]
    pts = {i: [j for j, c in enumerate(p) if c == iso] for i, p in points.items()}
    pts = {i: p for i, p in pts.items() if p}
    if not own and not pts:
        return None
    ann = [i for i, a in enumerate(layout.get("annotations", []))
           if (leading(a.get("text", "")) or iso) != iso and _paper(a, layout) is None]
    return {"m": "mark", "own": own, "other": [i for i, c in enumerate(owners) if c and c != iso and i not in points],
            "pts": pts, "fade": [i for i in points if i not in pts and owners[i] != iso], "ann": ann}


def _about(path, layout):
    """The countries a chart with no country inside it is about."""
    title = layout.get("title") or {}
    title = title.get("text", "") if isinstance(title, dict) else title
    words = re.split(r"[_\W]+", path.stem.lower())
    by_word = {n.lower(): c for w in words for n in [w.capitalize()] for c in [leading(n)] if c}
    in_file = {FILE_WORDS[w] for w in words if w in FILE_WORDS} | set(by_word.values())
    return (find(title) | in_file) or {SOURCE_COUNTRY.get(path.parents[1].name)} - {None}


def _payload(html, start):
    """The JSON object after `start` in the page, or None."""
    i = html.find(start)
    if i < 0:
        return None
    try:
        return _DEC.raw_decode(html, i + len(start))[0]
    except ValueError:
        return None


def _views(path, html):
    """{ISO3: view} for every country in the chart."""
    table = _payload(html, "const D = ")
    if isinstance(table, dict) and isinstance(table.get("countries"), list):
        kind = "profile" if "location.hash" in html else "matrix"
        return {c["iso"]: {"m": kind} for c in table["countries"] if "iso" in c}
    arrows = _payload(html, "var P = ")
    if isinstance(arrows, dict) and "series" in arrows:
        out = {}
        for i, s in enumerate(arrows["series"]):
            iso = leading(s["name"]) or CODES.get(s.get("label")) or leading(s.get("group") or "")
            if iso:
                out.setdefault(iso, {"m": "series", "s": []})["s"].append(i)
        if len(out) > 1:
            return out
        return {iso: {"m": "whole"} for iso in out or _about(path, {})}
    fig = chart_figure(html)
    if fig is None:
        return {}
    data, layout = fig
    isos = {leading(b.get("label", "")) for m in layout.get("updatemenus", []) for b in m.get("buttons", [])} - {None}
    if len(isos) > 1:
        return {iso: _menu_view(iso, layout) for iso in isos}
    panel_owners, subs = _panel_owners(data, layout)
    isos = {o[0] for o in panel_owners.values()}
    if len(isos) > 1:
        return {iso: _panels_view(iso, data, layout, panel_owners, subs) for iso in isos}
    titled = isos
    owners = _line_countries(data)
    points = {}
    for i, t in enumerate(data):
        p = point_countries(t)
        if p and (len(set(p) - {None}) > 1 or owners[i] is None):
            points[i] = p
            owners[i] = None
    isos = ({*owners} | {c for p in points.values() for c in p}) - {None}
    real = {i for i in isos if i[0] != "_"}
    if len(real) > 1 or (len(isos) > 1 and real):
        return {iso: _mark_view(iso, owners, points, layout) for iso in real}
    return {iso: {"m": "whole"} for iso in real | titled or _about(path, layout)}


@functools.lru_cache(maxsize=None)
def _cached(path, _mtime):
    html = path.read_text(encoding="utf-8")
    return {iso: v for iso, v in _views(path, html).items() if v and iso[0] != "_"}


def views(path):
    """{ISO3: view} for the chart at path (cached until the file changes)."""
    return _cached(path, path.stat().st_mtime_ns)
