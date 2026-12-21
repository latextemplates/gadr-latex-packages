#!/usr/bin/env python3
"""Generate docs/ for Zensical from the records in the repository root (Python >= 3.11, Node.js).

Usage: ./prepare-site.py && uvx zensical serve
"""
import json
import re
import shutil
import subprocess
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
GITHUB = "https://github.com/latextemplates/gadr-latex-packages"
SNIPPETS = "https://latextemplates.github.io/latex-snippets/"
CATALOG = "https://raw.githubusercontent.com/latextemplates/latex-snippets/main/snippets.config.mjs"
NO_RECORD = {"AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md"}

INTRO = f"""# Which LaTeX package for which problem?

Each page takes one problem, lists the packages that solve it, and names their pros and cons.

!!! tip "Looking for code to copy?"

    [**LaTeX Snippets**]({SNIPPETS}) shows the packages in use: source code next to the rendered output.

The pages are [problem-space decision records (GADR)](https://adr.github.io/gadr/).
Which package the latextemplates use is recorded in the
[decision records of the template generator](https://github.com/latextemplates/generator-latex-template/tree/main/docs/decisions).

<!-- This page is generated, so the edit button would lead nowhere. -->
<style>.md-content__button {{ display: none; }}</style>
"""


def snippets_by_record():
    """Read the latex-snippets catalog: record name -> [(slug, title)]."""
    with urllib.request.urlopen(CATALOG, timeout=30) as response:
        source = response.read()
    catalog = json.loads(subprocess.run(
        ["node", "--input-type=module"], check=True, capture_output=True,
        input=source + b"\nconsole.log(JSON.stringify(snippets));").stdout)
    result = {}
    for slug, meta in catalog.items():
        record = meta.get("gadr") or meta.get("mwe", "").split("/")[0]
        result.setdefault(record, []).append((slug, meta.get("title", f"`{slug}`")))
    return result


def link_sources(text):
    """Link directories and source files on GitHub: Pages has no directory listing and offers .tex as download."""
    text = re.sub(r"\]\(([\w-]+/)\)", rf"]({GITHUB}/tree/main/\1)", text)
    return re.sub(r"\]\(([\w./-]+\.(?:tex|puml|bib|sh))\)", rf"]({GITHUB}/blob/main/\1)", text)


def main():
    nav = tomllib.loads((ROOT / "zensical.toml").read_text())["project"]["nav"]
    sections = [(name, pages) for entry in nav for name, pages in entry.items() if isinstance(pages, list)]
    listed = [page for _, pages in sections for page in pages]
    records = {path.name for path in ROOT.glob("*.md")} - NO_RECORD
    if sorted(listed) != sorted(records):
        raise SystemExit(f"nav in zensical.toml differs from the records: {sorted(records ^ set(listed)) or 'duplicates'}")

    snippets = snippets_by_record()
    shutil.rmtree(DOCS, ignore_errors=True)
    DOCS.mkdir()
    index = INTRO
    for name, pages in sections:
        index += f"\n## {name}\n\n"
        for page in pages:
            heading, body = (ROOT / page).read_text().split("\n", 1)
            index += f"- [{heading.removeprefix('# ')}]({page})\n"
            links = ", ".join(f"[{title}]({SNIPPETS}snippets/{slug})" for slug, title in snippets.get(page[:-3], []))
            if links:
                heading += f'\n\n!!! tip "See it in LaTeX Snippets"\n\n    Source code and rendered output: {links}'
            (DOCS / page).write_text(f"{heading}\n{link_sources(body)}")
    (DOCS / "index.md").write_text(index)
    for image in ROOT.glob("*/*.png"):
        if image.parent != DOCS:
            target = DOCS / image.relative_to(ROOT)
            target.parent.mkdir(exist_ok=True)
            shutil.copy(image, target)


if __name__ == "__main__":
    main()
