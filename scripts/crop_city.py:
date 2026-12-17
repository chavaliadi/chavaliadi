"""Crop the generated 3D contribution city to the most recent N weeks.

The generator always draws a full year and has no option for a shorter range.
Each day is one top-level <g transform="translate(x y)"> inside the first big
<g>, laid out week by week (7 days per week). We drop the oldest weeks, slide
the rest back to the origin, scale the board up to fill the canvas, fix the
date label, and drop the contribution count (it still covers the full year).

Usage: crop_city.py WEEKS file1.svg [file2.svg ...]
Run it once per generation (the generator rewrites the SVGs from scratch each time).
"""
import re
import sys
from datetime import date, timedelta
from xml.dom import minidom

WEEK_DX, WEEK_DY = 20.0, 11.547  # one week step along the board
CANVAS_W, CANVAS_H = 1280, 850


def kids(node):
    return [c for c in node.childNodes if c.nodeType == 1]


def crop(path, weeks):
    doc = minidom.parse(path)
    svg = doc.documentElement
    city = next(c for c in kids(svg) if c.tagName == "g" and (not c.hasAttribute("transform") or "scale" in c.getAttribute("transform")))
    if city.hasAttribute("transform"):
        print(f"{path}: already cropped, skipping")
        return
    days = kids(city)
    total_weeks = -(-len(days) // 7)
    drop_weeks = max(total_weeks - weeks, 0)
    for g in days[: drop_weeks * 7]:
        city.removeChild(g)
    # slide remaining days back along the board
    for g in days[drop_weeks * 7:]:
        x, y = map(float, re.findall(r"-?[\d.]+", g.getAttribute("transform")))
        g.setAttribute("transform", f"translate({x - drop_weeks * WEEK_DX:.2f} {y - drop_weeks * WEEK_DY:.2f})")
    # scale + centre the board
    keep = kids(city)
    pts = [tuple(map(float, re.findall(r"-?[\d.]+", g.getAttribute("transform")))) for g in keep]
    w = max(p[0] for p in pts) - min(p[0] for p in pts) + 40
    scale = min(1.9, (CANVAS_W - 160) / w)
    cx = (max(p[0] for p in pts) + min(p[0] for p in pts)) / 2
    top = min(p[1] for p in pts)
    tx = CANVAS_W / 2 - cx * scale
    ty = 70 - top * scale
    city.setAttribute("transform", f"translate({tx:.1f} {ty:.1f}) scale({scale:.3f})")
    # date label + contribution count
    for t in doc.getElementsByTagName("text"):
        txt = "".join(n.data for n in t.childNodes if n.nodeType == 3).strip()
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}) / (\d{4}-\d{2}-\d{2})", txt)
        if m:
            end = date.fromisoformat(m.group(2))
            start = date.fromisoformat(m.group(1)) + timedelta(weeks=drop_weeks)
            t.childNodes[0].data = f"{start} / {end}"
    # remove the "N contributions" label (it counts the full year)
    for t in list(doc.getElementsByTagName("text")):
        txt = "".join(n.data for n in t.childNodes if n.nodeType == 3).strip()
        if txt == "contributions":
            prev = t.previousSibling
            while prev is not None and prev.nodeType != 1:
                prev = prev.previousSibling
            t.parentNode.removeChild(t)
            if prev is not None and prev.tagName == "text":
                prev.parentNode.removeChild(prev)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg.toxml())
    print(f"{path}: kept {len(keep)} days ({total_weeks - drop_weeks} weeks), scale {scale:.2f}")


if __name__ == "__main__":
    n = int(sys.argv[1])
    for p in sys.argv[2:]:
        crop(p, n)
