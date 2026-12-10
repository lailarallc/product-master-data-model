#!/usr/bin/env python3
"""Build site/public/downloads/erd.svg from a serialization of the live D3 ERD.

DECISIONS 2026-06-10: erd.svg is regenerated from the live render, never
hand-edited. This script is the "clean" step of that workflow, written down
so the wrapper text (aria-label, title, subtitle) has a source to edit.

Workflow:
  1. cd site && npm run dev
  2. Open the page, switch the ERD to Interactive (or run
     window.__initD3Erd() in the console).
  3. Save new XMLSerializer().serializeToString(
         document.getElementById('erd-interactive-svg'))
     to a file.
  4. python scripts/build_erd_svg.py <that file>
     (writes site/public/downloads/erd.svg; pass a second path to write
     elsewhere)

Clean step: drop the interactive-only marker and all class / data-* /
tabindex / role / aria-label / style attributes, drop the pan/zoom
transform, add the XML declaration, background rect, title block and a
10px downward shift for the title.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO / "site" / "public" / "downloads" / "erd.svg"

SVG_NS = "http://www.w3.org/2000/svg"

# Wrapper text. This is the only text in erd.svg that does not come from
# site/src/components/ERDInteractive.astro.
ARIA_LABEL = "Product Master Data Model: Entity Relationship Diagram"
TITLE = "Product Master Data Model: CHP-0009"
SUBTITLE = "master.lailarallc.com | Lailara LLC"
BACKGROUND = "#f5f3ee"

DROP_ATTRS = {"class", "tabindex", "role", "aria-label", "style"}


def local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def attrs_of(el: ET.Element) -> str:
    parts = []
    for k, v in el.attrib.items():
        k = local(k)
        if k in DROP_ATTRS or k.startswith("data-"):
            continue
        parts.append(f"{k}={quoteattr(v)}")
    return (" " + " ".join(parts)) if parts else ""


def emit(el: ET.Element, depth: int, out: list[str]) -> None:
    pad = "  " * depth
    tag = local(el.tag)
    children = list(el)
    if tag == "text" or (not children and el.text and el.text.strip()):
        out.append(f"{pad}<{tag}{attrs_of(el)}>{escape(el.text or '')}</{tag}>")
    elif not children:
        out.append(f"{pad}<{tag}{attrs_of(el)}/>")
    else:
        out.append(f"{pad}<{tag}{attrs_of(el)}>")
        for c in children:
            emit(c, depth + 1, out)
        out.append(f"{pad}</{tag}>")


def build(serialized: str) -> str:
    svg = ET.fromstring(serialized)
    ns = {"s": SVG_NS}
    w, h = svg.attrib["viewBox"].split()[2:]
    marker = svg.find("s:defs/s:marker[@id='erd-arrow']", ns)
    root = svg.find("s:g[@id='erd-zoom-root']", ns)
    edges = root.find("s:g[@class='erd-edges']", ns)
    nodes = root.find("s:g[@class='erd-nodes']", ns)
    if marker is None or edges is None or nodes is None:
        sys.exit("serialization is missing the arrow marker, edges or nodes; "
                 "was the Interactive view initialized?")

    cx = float(w) / 2
    cx_s = f"{cx:g}"
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="{SVG_NS}" xmlns:xlink="http://www.w3.org/1999/xlink"',
        f'     viewBox="0 0 {w} {h}" width="{w}" height="{h}"',
        f"     aria-label={quoteattr(ARIA_LABEL)}>",
        "",
        "  <!-- Background -->",
        f'  <rect width="{w}" height="{h}" fill="{BACKGROUND}"/>',
        "",
        "  <defs>",
    ]
    emit(marker, 2, out)
    out += [
        "  </defs>",
        "",
        "  <!-- Title -->",
        f'  <text x="{cx_s}" y="22" text-anchor="middle" '
        "font-family=\"'Playfair Display', Georgia, serif\" "
        f'font-size="14" font-weight="700" fill="#0d0d0d">{escape(TITLE)}</text>',
        f'  <text x="{cx_s}" y="36" text-anchor="middle" '
        "font-family=\"'Source Sans 3', Arial, sans-serif\" "
        f'font-size="10" fill="#595959">{escape(SUBTITLE)}</text>',
        "",
        '  <g transform="translate(0,10)">',
        "",
        "    <!-- Edges -->",
        '    <g class="erd-edges">',
    ]
    for c in edges:
        emit(c, 3, out)
    out += ["    </g>", "", "    <!-- Nodes -->"]
    for node in nodes:
        out += ["", f"    <!-- {node.attrib.get('data-id', '')} -->"]
        emit(node, 2, out)
    out += ["", "  </g>", "</svg>", ""]
    return "\n".join(out)


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    src = Path(sys.argv[1]).read_text(encoding="utf-8")
    dest = Path(sys.argv[2]) if len(sys.argv) == 3 else DEFAULT_OUT
    dest.write_text(build(src), encoding="utf-8", newline="\n")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
