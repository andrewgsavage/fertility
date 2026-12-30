import filecmp
import json
import os
import pathlib
import shutil
import sys
import types

import sphinx.util.osutil

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "_ext"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from common.country_views import views  # noqa: E402
from country_pages import page_isos  # noqa: E402

project = "Fertility"
copyright = "2026, Andrew Savage"
author = "Andrew Savage"

extensions = [
    "myst_parser",
    "sphinx_design",
    "scatter_controls",
    "sources_registry",
    "search_log",
    "ai_pages",
    "country_pages",
    "redirects",
]

# AI-drafted pages are hidden from the navigation unless the reader asks for them
# (docs/_ext/ai_pages.py). DOCS_SHOW_AI=1 shows them by default, e.g. when hosting locally.
ai_pages_show_default = os.environ.get("DOCS_SHOW_AI") == "1"

myst_enable_extensions = [
    "colon_fence",
]

# Lets #heading-slug links resolve; they break without it.
myst_heading_anchors = 3

html_theme = "furo"
html_title = "Fertility"
html_static_path = ["_static"]
html_css_files = ["diagram-rows.css"]

# --- Copy generated outputs into _static so pages can reference them ---
#
# Each analysis/<SOURCE>/outputs folder (HFD, ONS, OWID, eurostat, ...) holds
# the git-tracked, canonical outputs of that source's analysis scripts. At
# build time every one is mirrored into docs/_static/<source, lowercased>/
# (e.g. analysis/HFD/outputs -> _static/hfd/) so pages can reference the files as
# ordinary static assets. The copies are gitignored, not duplicated in git.
# A new analysis/ folder with an outputs/ dir is picked up automatically.
_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
_OUTPUT_DIRS = {
    src.parent.name.lower(): src
    for src in sorted((_REPO_ROOT / "analysis").glob("*/outputs"))
    if src.is_dir()
}


# The Dark Reader browser extension darkens Plotly charts but treats SVG fills as
# text colours, so it turns the legend's white box light along with its text and
# the legend becomes unreadable. When Dark Reader is on it marks the page's <html>;
# only then, make legend boxes transparent (Dark Reader lightens any colour given
# here, but leaves fill-opacity alone). Without Dark Reader nothing changes.
_DARK_READER_STYLE = (
    '<style>html[data-darkreader-scheme="dark"] .legend .bg { fill-opacity: 0 !important; }</style>'
)


def _static_bytes(path, script=None, isos=()):
    """A file's bytes as served from _static: chart pages get _DARK_READER_STYLE, and ones that
    cover a country with a page (isos) can show it alone (docs/_static/country-view.js at script).

    The bytes must be the same on every run (hence sort_keys: views() builds dicts from sets), or
    _sync_dir rewrites every such chart on every build."""
    data = path.read_bytes()
    if path.suffix != ".html":
        return data
    head = _DARK_READER_STYLE if b"plotly" in data else ""
    mine = {iso: v for iso, v in views(path).items() if iso in isos and v["m"] != "whole"} if isos else {}
    if mine:
        head += (f"<script>window.COUNTRY_VIEWS={json.dumps(mine, separators=(',', ':'), sort_keys=True)}</script>"
                 f'<script src="{script}"></script>')
        data = data.replace(b"Plotly.newPlot(", b"countryPlot(", 1)
        # The two kinds of chart that draw from one JSON object instead (see country_views.py).
        for start, wrap in ((b"var P = {", b"countrySeries"), (b"const D = {", b"countryMatrix")):
            i = data.find(start)
            if i >= 0:
                i += len(start) - 1
                text = data[i:].decode("utf-8")
                end = i + len(text[: json.JSONDecoder().raw_decode(text)[1]].encode("utf-8"))
                data = data[:i] + wrap + b"(" + data[i:end] + b")" + data[end:]
    if head:
        data = data.replace(b"<head>", b"<head>\n" + head.encode(), 1)
    return data


# Sphinx compares the contents of every static file with its built copy on every build. Windows Defender
# scans each .html as it is opened, so over 500 charts that took most of a one-page rebuild. Copies keep
# the source's modification time, so compare size and time first and read only files where they differ.
sphinx.util.osutil.filecmp = types.SimpleNamespace(
    cmp=lambda a, b, shallow=True: filecmp.cmp(a, b, shallow=True))


def _sync_dir(src, dest):
    """Mirror src into dest, touching only files whose content differs.

    Rewriting unchanged files would look like an edit to sphinx-autobuild
    (which watches docs/), triggering an endless rebuild/reload loop.
    """
    wanted = set()
    isos = set(page_isos().values())
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        wanted.add(rel)
        target = dest / rel
        if path.suffix == ".html":
            data = _static_bytes(path, "../" * len(rel.parts) + "country-view.js", isos)
            if target.exists() and target.read_bytes() == data:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            continue
        if target.exists() and filecmp.cmp(path, target, shallow=False):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    if dest.exists():
        for path in dest.rglob("*"):
            if path.is_file() and path.relative_to(dest) not in wanted:
                path.unlink()


def _copy_outputs(app, config):
    static_dir = pathlib.Path(app.confdir) / "_static"
    for name, src in _OUTPUT_DIRS.items():
        _sync_dir(src, static_dir / name)


def setup(app):
    app.connect("config-inited", _copy_outputs)
