"""Keep the URLs of moved pages working.

`redirects.yaml` maps each old docname to its new one. After an HTML build, a small page is written
at each old address that sends the reader on, keeping any ?query and #heading. Add a line there
when moving or renaming a page.
"""

import json
import pathlib
import posixpath

import yaml

FILE = pathlib.Path(__file__).with_name("redirects.yaml")


def _write(app, exception):
    if exception or app.builder.format != "html":
        return
    for old, new in yaml.safe_load(FILE.read_text(encoding="utf-8")).items():
        if old in app.env.all_docs:
            raise ValueError(f"redirects.yaml: {old} is still a page")
        if new not in app.env.all_docs:
            raise ValueError(f"redirects.yaml: {old} points to {new}, which is not a page")
        url = posixpath.relpath(new, posixpath.dirname(old) or ".") + ".html"
        out = pathlib.Path(app.builder.outdir) / f"{old}.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Page moved</title>'
            f"<script>location.replace({json.dumps(url)} + location.search + location.hash)</script>"
            f'<noscript><meta http-equiv="refresh" content="0; url={url}"></noscript>'
            f'<link rel="canonical" href="{url}"></head>'
            f'<body>This page has moved <a href="{url}">here</a>.</body></html>\n',
            encoding="utf-8")


def setup(app):
    app.connect("build-finished", _write)
    return {"version": "1", "parallel_read_safe": True}
