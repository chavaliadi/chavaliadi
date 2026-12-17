"""Turn the generated 3D contribution SVG into a clean LEGO-only picture.

The generator always draws a full year plus a language pie, stats and labels,
and has no switches for any of it. After it runs, this script:
  1. keeps only the most recent N weeks of the city (7 days per week),
  2. removes everything else (pie chart, stars/forks, labels, date),
  3. swaps the flat background for a soft glow that fades into the page colour,
  4. puts a LEGO stud on every tile and brick,
  5. sets a tight viewBox so there is no empty space around the board.

Usage: crop_city.py WEEKS file1.svg [file2.svg ...]
Run it once per generation (the generator rewrites the SVGs from scratch).
"""
import re
import sys
from xml.dom import minidom

WEEK_DX, WEEK_DY = 20.0, 11.547  # one week step along the board
CANVAS_W = 1280
MARGIN = 60
STUD_RX, STUD_RY, STUD_H = 7.5, 4.3, 3.2  # stud size, in board units


def kids(node):
    return [c for c in node.childNodes if c.nodeType == 1]


def nums(s):
    return tuple(map(float, re.findall(r"-?[\d.]+", s)))


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def crop(path, weeks):
    doc = minidom.parse(path)
    svg = doc.documentElement
    top = kids(svg)
    city = next(c for c in top if c.tagName == "g" and (not c.hasAttribute("transform") or "scale" in c.getAttribute("transform")))
    if city.hasAttribute("transform"):
        print(f"{path}: already processed, skipping")
        return

    # 1. keep the last N weeks
    days = kids(city)
    total_weeks = -(-len(days) // 7)
    drop = max(total_weeks - weeks, 0)
    for g in days[: drop * 7]:
        city.removeChild(g)
    for g in days[drop * 7:]:
        x, y = nums(g.getAttribute("transform"))
        g.setAttribute("transform", f"translate({x - drop * WEEK_DX:.2f} {y - drop * WEEK_DY:.2f})")
    keep = kids(city)
    pts = [nums(g.getAttribute("transform")) for g in keep]
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)

    # 2. remove everything except style, background and the city
    for c in top:
        if c is not city and c.tagName == "g":
            svg.removeChild(c)

    # LEGO studs: one round stud on the top face of every tile and brick
    for g in keep:
        top_rect = next(k for k in kids(g) if k.tagName == "rect")
        level = top_rect.getAttribute("class").rsplit("-", 1)[-1]
        stud = doc.createElement("g")
        stud.setAttribute("transform", "translate(18 0)")
        body = doc.createElement("path")
        body.setAttribute("d", f"M-{STUD_RX} 0 L-{STUD_RX} -{STUD_H} L{STUD_RX} -{STUD_H} L{STUD_RX} 0 A{STUD_RX} {STUD_RY} 0 0 1 -{STUD_RX} 0 Z")
        body.setAttribute("class", f"cont-left-{level}")
        cap = doc.createElement("ellipse")
        cap.setAttribute("cy", f"-{STUD_H}")
        cap.setAttribute("rx", str(STUD_RX)); cap.setAttribute("ry", str(STUD_RY))
        cap.setAttribute("class", f"cont-top-{level}")
        shine = doc.createElement("ellipse")
        shine.setAttribute("cy", f"-{STUD_H}")
        shine.setAttribute("rx", str(STUD_RX)); shine.setAttribute("ry", str(STUD_RY))
        shine.setAttribute("fill", "#ffffff"); shine.setAttribute("fill-opacity", "0.16")
        for part in (body, cap, shine):
            stud.appendChild(part)
        g.appendChild(stud)

    # scale the board to the canvas width, then frame it tightly
    scale = min(1.9, (CANVAS_W - 2 * MARGIN) / (maxx - minx + 40))
    left = (minx - 20) * scale
    right = (maxx + 20) * scale
    upper = (miny - 45) * scale   # tall bricks rise above their tile
    lower = (maxy + 30) * scale
    vw, vh = right - left + 2 * MARGIN, lower - upper + 2 * MARGIN
    city.setAttribute("transform", f"translate({MARGIN - left:.1f} {MARGIN - upper:.1f}) scale({scale:.3f})")
    svg.setAttribute("width", f"{vw:.0f}")
    svg.setAttribute("height", f"{vh:.0f}")
    svg.setAttribute("viewBox", f"0 0 {vw:.0f} {vh:.0f}")

    # 3. background: page colour at the edges, a soft glow behind the board
    style = "".join(n.data for s in doc.getElementsByTagName("style") for n in s.childNodes if n.nodeType in (3, 4))
    bg = re.search(r"\.fill-bg\s*\{[^}]*fill:\s*(#[0-9a-fA-F]{6})", style).group(1)
    dark = sum(int(bg[i:i + 2], 16) for i in (1, 3, 5)) < 384
    glow = mix(bg, "#3b6fd4" if dark else "#4b8bf0", 0.16 if dark else 0.10)
    defs = doc.createElement("defs")
    grad = doc.createElement("radialGradient")
    for k, v in (("id", "glow"), ("cx", "50%"), ("cy", "48%"), ("r", "62%")):
        grad.setAttribute(k, v)
    for off, col in (("0", glow), ("1", bg)):
        stop = doc.createElement("stop")
        stop.setAttribute("offset", off)
        stop.setAttribute("stop-color", col)
        grad.appendChild(stop)
    defs.appendChild(grad)
    rect = next(c for c in kids(svg) if c.tagName == "rect")
    rect.setAttribute("x", "0"); rect.setAttribute("y", "0")
    rect.setAttribute("width", f"{vw:.0f}"); rect.setAttribute("height", f"{vh:.0f}")
    rect.setAttribute("fill", "url(#glow)")
    rect.removeAttribute("class")
    svg.insertBefore(defs, rect)

    with open(path, "w", encoding="utf-8") as f:
        f.write(svg.toxml())
    print(f"{path}: {len(keep)} days, {total_weeks - drop} weeks, {vw:.0f}x{vh:.0f}")


if __name__ == "__main__":
    n = int(sys.argv[1])
    for p in sys.argv[2:]:
        crop(p, n)
