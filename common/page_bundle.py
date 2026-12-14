"""Bundle one built docs page and the files it loads, to publish as a private artifact.

    pixi run page-bundle docs/hfd/smaller-families.md    (or hfd/smaller-families)

Writes docs/_build/artifact/<page>/: the page as index.html, with its stylesheets,
scripts and images at their site paths, and files.json listing them for publish_files.
Plotly charts are written into the page, and Plotly itself is bundled (4.6 MB), because
its CDN didn't load in the artifact on the phone. Charts with their own controls keep
their iframe (frames_left). One made with another Plotly version than the installed one
still needs the CDN, so it won't show (wont_show). Links to other pages are left as they
are and won't open in the artifact. Builds the page first if its .md is newer than its .html.
"""

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

import plotly

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
HTML = DOCS / "_build" / "html"
OUT = DOCS / "_build" / "artifact"

ATTR = re.compile(r'\b(src|href)="([^"]*)"')
CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""")


def page_name(arg):
    p = arg.replace("\\", "/").strip("/")
    for prefix in ("docs/_build/html/", "docs/"):
        if p.startswith(prefix):
            p = p[len(prefix):]
    return re.sub(r"\.(md|html|rst|ipynb)$", "", p)


def ensure_built(name):
    src = next((DOCS / f"{name}{ext}" for ext in (".md", ".rst", ".ipynb")
                if (DOCS / f"{name}{ext}").exists()), None)
    html = HTML / f"{name}.html"
    if src is None:
        sys.exit(f"No docs/{name}.md")
    if html.exists() and html.stat().st_mtime >= src.stat().st_mtime:
        return html
    host = DOCS / "_build" / "host.log"
    if host.exists() and time.time() - host.stat().st_mtime < 15:
        # docs-host is rebuilding; a second build at once would clash.
        end = time.time() + 300
        while time.time() < end:
            if html.exists() and html.stat().st_mtime >= src.stat().st_mtime:
                return html
            time.sleep(2)
        sys.exit(f"docs-host hasn't rebuilt {html} after 5 minutes")
    subprocess.run([sys.executable, "-m", "sphinx", "-q", str(DOCS), str(HTML)], check=True)
    return html


def local(ref):
    """The path part of a reference to a file of this site, or None."""
    parts = urlsplit(ref)
    if parts.scheme or parts.netloc or ref.startswith(("#", "/", "data:")) or not parts.path:
        return None
    return unquote(parts.path)


# Furo reads localStorage (the theme) without a try; an artifact's frame may refuse
# storage, which would stop its scripts. Swap in an in-memory store when it does.
STORAGE_SHIM = """<script>for(const k of ["localStorage","sessionStorage"]){try{window[k].getItem("x")}catch(e){
const m=new Map();Object.defineProperty(window,k,{value:{getItem:x=>m.has(x)?m.get(x):null,
setItem:(x,v)=>m.set(x,String(v)),removeItem:x=>m.delete(x),clear:()=>m.clear(),
key:i=>[...m.keys()][i]??null,get length(){return m.size}}})}}</script>"""

IFRAME = re.compile(r'<iframe\b[^>]*\bsrc="([^"]+)"[^>]*>\s*</iframe>')
PLOTLY = re.compile(r'<script[^>]*\bsrc="https://cdn\.plot\.ly/[^"]+"[^>]*></script>')
PLOTLY_JS = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
PLOTLY_AS = "static/plotly.min.js"
CONFIG = "<script>window.PlotlyConfig = {MathJaxConfig: 'local'};</script>"

# A chart in a closed tab is drawn at Plotly's default width, so fit each one when its
# box gets a size. If Plotly didn't load, say so instead of leaving a blank box.
CHART_JS = """<script>{const ro=new ResizeObserver(es=>{for(const e of es){
const g=e.target.querySelector(".plotly-graph-div");
if(g&&g.data&&e.contentRect.width)Plotly.Plots.resize(g)}});
for(const b of document.querySelectorAll(".bundled-chart")){
if(window.Plotly)ro.observe(b);else b.textContent="Chart not shown: Plotly did not load."}}</script>"""


def bundle_plotly(text, at):
    """Point text's Plotly CDN tags (text served at at) at the bundled copy.

    Only where the tag's integrity hash is that of the installed copy, so a chart never
    runs on another version than the one it was made with.
    """
    digest = base64.b64encode(hashlib.sha256(PLOTLY_JS.read_bytes()).digest()).decode()
    src = Path(os.path.relpath(PLOTLY_AS, Path(at).parent)).as_posix()
    return PLOTLY.sub(lambda m: f'<script src="{src}"></script>' if digest in m.group(0)
                      else m.group(0), text)


def inline_chart(file):
    """(Plotly script tag, body) of a plain Plotly export, or None for any other chart."""
    text = file.read_text(encoding="utf-8")
    plotly = PLOTLY.findall(text)
    if (len(plotly) != 1 or text.count('class="plotly-graph-div"') != 1
            or text.count("<script") != 3 or CONFIG not in text
            or re.search(r"<(select|input|button)\b", text)):
        return None
    body = text[text.index("<body>") + len("<body>"):text.rindex("</body>")]
    return plotly[0], body.replace(plotly[0], "").replace(CONFIG, "")


def take_charts(page, text):
    """Swap the page's chart iframes for placeholders: new text, charts, Plotly tag, frames left."""
    charts, tag, left = [], None, []

    def sub(m):
        nonlocal tag
        rel = target_of(page, "src", m.group(1))
        chart = inline_chart(HTML / rel) if rel else None
        # One page can only load one version of Plotly.
        if not chart or (tag and chart[0] != tag):
            left.append(m.group(1))
            return m.group(0)
        tag = chart[0]
        style = re.search(r'\bstyle="([^"]*)"', m.group(0))
        charts.append(f'<div class="bundled-chart" style="{style.group(1) if style else ""}; '
                      f'box-sizing: border-box; overflow: hidden; background: white">{chart[1]}</div>')
        return f"<!--bundled-chart {len(charts) - 1}-->"

    return IFRAME.sub(sub, text), charts, tag, left


# An href the page loads (stylesheet, icon), rather than a link to follow.
HREF_LOADS = {".css", ".ico", ".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp"}


def served(rel):
    """Artifact path for a site path: the artifact server reserves names starting with _."""
    return "/".join(s.lstrip("_") or s for s in rel.split("/"))


def target_of(file, kind, ref):
    """Site path of the file of this site that a reference in file loads, or None."""
    path = local(ref)
    if not path or (kind == "href" and Path(path).suffix not in HREF_LOADS):
        return None
    target = (file.parent / path).resolve()
    if not target.is_file() or HTML.resolve() not in target.parents:
        return None
    return target.relative_to(HTML.resolve()).as_posix()


def refs_in(file, text):
    if file.suffix == ".css":
        return [("url", r) for r in CSS_URL.findall(text)]
    return ATTR.findall(text)


def collect(file, text, seen):
    """Add the files that file, with this text, loads to seen, by site path, recursively."""
    for kind, ref in refs_in(file, text):
        rel = target_of(file, kind, ref)
        if rel and rel not in seen:
            seen.add(rel)
            if Path(rel).suffix in (".css", ".html"):
                collect(HTML / rel, (HTML / rel).read_text(encoding="utf-8"), seen)


def relink(file, text, at):
    """Point text's references (file's, to be served at at) at their served paths."""
    here = Path(served(at)).parent

    def sub(m, kind=None):
        k = kind or m.group(1)
        ref = m.group(1) if kind else m.group(2)
        rel = target_of(file, k, ref)
        if not rel:
            return m.group(0)
        new = Path(os.path.relpath(served(rel), here)).as_posix()
        return f'url("{new}")' if kind else f'{k}="{new}"'

    if file.suffix == ".css":
        return CSS_URL.sub(lambda m: sub(m, "url"), text)
    return ATTR.sub(sub, text)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    name = page_name(sys.argv[1])
    page = ensure_built(name)
    out = OUT / name.replace("/", "__")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)  # rmtree leaves it if a shell sits in it

    text, charts, tag, left = take_charts(page, page.read_text(encoding="utf-8"))
    seen = set()
    collect(page, text, seen)
    for rel in sorted(seen):
        src, dest = HTML / rel, out / served(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in (".css", ".html"):
            new = relink(src, src.read_text(encoding="utf-8"), rel)
            dest.write_text(bundle_plotly(new, served(rel)), encoding="utf-8")
        else:
            shutil.copy2(src, dest)

    # The page itself moves to the root as index.html.
    index = relink(page, text, "index.html").replace("<head>", "<head>" + STORAGE_SHIM, 1)
    if charts:
        # Just before the first chart, so the text above it shows while Plotly loads.
        charts[0] = CONFIG + bundle_plotly(tag, "index.html") + charts[0]
    # After relink, which would otherwise search the chart data for references.
    index = re.sub(r"<!--bundled-chart (\d+)-->", lambda m: charts[int(m.group(1))], index)
    if charts:
        end = index.rindex("</body>")
        index = index[:end] + CHART_JS + index[end:]
    (out / "index.html").write_text(index, encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", text, re.S)
    files = [{"as": "index.html", "path": str(out / "index.html")}]
    files += [{"as": served(rel), "path": str(out / served(rel))} for rel in sorted(seen)]
    if any(f'{Path(PLOTLY_AS).name}"></script>' in Path(f["path"]).read_text(encoding="utf-8")
           for f in files if f["as"].endswith(".html")):
        shutil.copy2(PLOTLY_JS, out / PLOTLY_AS)
        files.append({"as": PLOTLY_AS, "path": str(out / PLOTLY_AS)})
    (out / "files.json").write_text(json.dumps(files, indent=1))
    size = sum(os.path.getsize(f["path"]) for f in files)
    print(json.dumps({
        "title": (title.group(1).split(" - ")[0].strip() if title else name),
        "files_json": str(out / "files.json"),
        "count": len(files),
        "charts_in_page": len(charts),
        "frames_left": left,
        "wont_show": [f["as"] for f in files if f["as"].endswith(".html")
                      and "https://cdn.plot.ly/" in re.sub(
                          r"<script(?![^>]*\bsrc=).*?</script>", "",
                          Path(f["path"]).read_text(encoding="utf-8"), flags=re.S)],
        "mb": round(size / 2**20, 1),
    }, indent=1))


if __name__ == "__main__":
    main()
