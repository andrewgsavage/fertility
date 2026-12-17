import filecmp
import os
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "_ext"))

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


def _static_bytes(path):
    """A file's bytes as served from _static: chart pages get _DARK_READER_STYLE."""
    data = path.read_bytes()
    if path.suffix == ".html" and b"plotly" in data:
        data = data.replace(b"<head>", b"<head>\n" + _DARK_READER_STYLE.encode(), 1)
    return data


def _sync_dir(src, dest):
    """Mirror src into dest, touching only files whose content differs.

    Rewriting unchanged files would look like an edit to sphinx-autobuild
    (which watches docs/), triggering an endless rebuild/reload loop.
    """
    wanted = set()
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        wanted.add(rel)
        target = dest / rel
        if path.suffix == ".html":
            data = _static_bytes(path)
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
