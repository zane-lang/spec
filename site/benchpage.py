#!/usr/bin/env python3
"""
The page that langbench, memorybench and the landing page share.

template.html holds the whole style and all of the script. Each harness builds
a page as plain data and calls render(), so a change to the template reaches
every page the next time each one is rendered. The output needs no other file.

A page is a dict:
    title, intro    the heading and the sentence under it
    banner          a remark on the whole page (optional)
    code            True when the test names are program names (optional)
    links           the landing page's entries: {name, title, text, href}
    overview        intro, columns, and rows of {id, cells}; a cell is
                    {text} or {time}, with best to mark it, and a
                    column is {label, zane}
    tests           see below
    about           [label, text] pairs on how the run was made
    source          the folder in the repository the page comes from

A test is a dict:
    id, name, title, summary
    warnings        remarks on the measurements, shown above the chart
    facts           {label, text, links} entries; a link is {text, href}
    views           one chart each: id, label, caption, log, multiples, rows.
                    A row is {name, zane} with either value, low and high in
                    seconds, or a text shown in place of a bar. The first view
                    is the default.
    notes           paragraphs; notes_stale marks them as another run's

Usage, to render the landing page:
    python3 site/benchpage.py
"""

import json
import os
import re

SITE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(SITE_DIR, "template.html")
INDEX    = os.path.join(SITE_DIR, "index.html")

LANDING = {
    "title": "Zane benchmarks",
    "intro": "The pinned results of the two benchmarks in the Zane specification repository.",
    "links": [
        {"name": "langbench", "title": "Zane against other languages", "href": "langbench/",
         "text": "The same programs written in Zane, C, C++, Rust, Go, D, Zig and OCaml, "
                 "built by each language's release compiler and timed as whole processes."},
        {"name": "memorybench", "title": "The memory model, in C", "href": "memorybench/",
         "text": "A C program that models Zane's memory design and compares it with malloc, "
                 "a pool and an arena."},
    ],
    "source": "",
}


def render(page):
    """Fill the template with *page*, returning the HTML."""
    with open(TEMPLATE) as f:
        template = f.read()
    # The data sits in an inline <script>. "<" appears only inside JSON
    # strings, so escaping it everywhere keeps a string from closing the tag.
    data = json.dumps(page, indent=1, ensure_ascii=False).replace("<", "\\u003c")
    return template.replace("__PAGE_JSON__", data)


def load_notes(path):
    """Parse an explanations.txt into {test id: [paragraph]}.

    A line "[test id]" opens a test's block. A blank line starts a new
    paragraph, and a line that starts with "#" is a comment.
    """
    if not os.path.exists(path):
        return {}
    notes, blocks, fresh = {}, None, True
    with open(path) as f:
        for line in f:
            text = line.strip()
            header = re.fullmatch(r"\[([^\]]+)\]", text)
            if header:
                blocks, fresh = notes.setdefault(header.group(1), []), True
            elif text.startswith("#"):
                continue
            elif not text:
                fresh = True
            elif blocks is not None:
                if fresh:
                    blocks.append(text)
                else:
                    blocks[-1] += " " + text
                fresh = False
    return notes


if __name__ == "__main__":
    with open(INDEX, "w") as f:
        f.write(render(LANDING))
    print(f"Generated {INDEX}")
