"""Remove the radar chart from the generated 3D contribution SVGs.

The generator has no option to hide it, so after it runs we delete the
top-level <g> that contains the element with class="radar".
Safe to run more than once.
"""
import sys
from xml.dom import minidom


def has_radar(node):
    for child in node.childNodes:
        if child.nodeType != 1:
            continue
        if "radar" in (child.getAttribute("class") or "").split():
            return True
        if has_radar(child):
            return True
    return False


def strip(path):
    doc = minidom.parse(path)
    svg = doc.documentElement
    removed = 0
    for child in list(svg.childNodes):
        if child.nodeType == 1 and child.tagName == "g" and has_radar(child):
            svg.removeChild(child)
            removed += 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg.toxml())
    print(f"{path}: removed {removed} radar group(s)")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        strip(p)
