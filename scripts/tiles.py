"""Draws the project tiles and the field-to-table strip into assets/.

These only change when the projects do: edit, run `python scripts/tiles.py`, commit.
"""
import math
import random
from pathlib import Path

from theme import THEMES, svg

ASSETS = Path(__file__).resolve().parent.parent / "assets"
W, H, SCENE = 640, 400, 262


def surge(t):
    """Surge climbs a shoreline; each building is marked as the water reaches it."""
    ground = lambda x: 232 - 118 * ((x / W) ** 1.25)
    css = (".wa{animation:wa 9s ease-in-out infinite}@keyframes wa{0%,8%{transform:translateY(96px)}55%,75%{transform:none}100%{transform:translateY(96px)}}"
           ".hit{animation:9s linear infinite}")
    level = 150                                      # water surface at full surge
    out = [f'<g class="wa"><rect x="0" y="{level}" width="{W}" height="230" fill="{t["water"]}" opacity=".55"/>'
           f'<path d="M0 {level}H{W}" stroke="{t["water"]}" stroke-width="3"/></g>']
    pts = " ".join(f"L{x} {ground(x):.0f}" for x in range(0, W + 1, 20))
    out.append(f'<path d="M0 {SCENE}{pts}V{SCENE}Z" fill="{t["panel"]}"/><path d="M{pts[1:]}" fill="none" stroke="{t["ramp"][2]}" stroke-width="3"/>')
    for i in range(9):
        x, w, h = 72 + i * 61, 32, (24, 32, 27)[i % 3]
        y = ground(x + w / 2) + 3
        flooded = y > level + 4
        style = ""
        if flooded:
            # ease-in-out rise from +96px to 0 between 8% and 55%
            need = (level + 96 - y) / 96
            lo, hi = 0, 1
            for _ in range(30):
                mid = (lo + hi) / 2
                if mid * mid * (3 - 2 * mid) < need: lo = mid
                else: hi = mid
            on, off = 8 + 47 * lo, 75 + 25 * (1 - lo)
            css += (f"@keyframes h{i}{{0%,{on:.0f}%{{fill:{t['ink']}}}{on + 3:.0f}%,{off:.0f}%{{fill:{t['alert']}}}"
                    f"{min(off + 3, 100):.0f}%,100%{{fill:{t['ink']}}}}}")
            style = f' class="hit" style="animation-name:h{i}"'
        fill = t["alert"] if flooded else t["ink"]
        out.append(f'<path{style} fill="{fill}" d="M{x} {y:.0f}v{-h}l{w / 2} -13l{w / 2} 13v{h}z"/>')
    return css, "".join(out)


def flood(t):
    """Contours of a basin; rain runs downhill and ponds at the bottom."""
    cx, cy = 372, 142
    def ring(r, seed):
        pts = []
        for k in range(72):
            a = k / 72 * math.tau
            rr = r * (1 + .13 * math.sin(2 * a + .7) + .08 * math.sin(3 * a + 2) + .03 * math.sin(5 * a + seed))
            pts.append(f"{cx + 1.75 * rr * math.cos(a):.1f} {cy + .82 * rr * math.sin(a):.1f}")
        return "M" + "L".join(pts) + "Z"
    out = [f'<path d="{ring(42 + i * 30, i * .3)}" fill="none" stroke="{t["ramp"][min(6, i // 2 + 1)]}" stroke-width="{3 if i % 4 == 0 else 1.5}"/>'
           for i in range(1, 12)]
    out.append(f'<g transform="translate({cx} {cy})"><g class="po"><path transform="translate({-cx} {-cy})" d="{ring(52, 0)}" fill="{t["water"]}"/></g></g>')
    runs = ["M40 40C120 60 170 96 230 106S320 128 352 140", "M600 36C560 70 500 84 460 104S400 130 384 140",
            "M150 236C210 214 250 196 300 180S350 156 364 146"]
    for i, d in enumerate(runs):
        out.append(f'<path class="ru" pathLength="100" style="animation-delay:{-i * .55:.2f}s" d="{d}" fill="none" stroke="{t["water"]}" stroke-width="5" stroke-linecap="round"/>')
    css = (".po{animation:po 8s ease-in-out infinite}@keyframes po{0%{transform:scale(.12)}70%,85%{transform:none}100%{transform:scale(.12)}}"
           ".ru{stroke-dasharray:16 100;stroke-dashoffset:16;animation:ru 2.6s linear infinite}@keyframes ru{from{stroke-dashoffset:16}to{stroke-dashoffset:-100}}")
    return css, "".join(out)


def lint(t):
    """A scan line checks each parcel and flags the self-intersecting one."""
    boxes = [(58, 34), (190, 34), (322, 34), (454, 34), (58, 148), (190, 148), (322, 148), (454, 148)]
    shapes = ["0 8 104 0 98 82 6 88", "4 0 110 10 104 90 0 80", "0 0 106 4 112 60 60 88 6 84", "6 6 102 0 108 84 0 90",
              "0 10 60 0 108 14 100 86 4 90", None, "0 0 108 6 98 90 10 82", "8 0 104 8 110 88 0 84"]
    out, css = [], ".sc{animation:sc 7s linear infinite}@keyframes sc{0%{transform:translateX(0)}70%,100%{transform:translateX(600px)}}.ck{animation:7s linear infinite}"
    for i, ((x, y), pts) in enumerate(zip(boxes, shapes)):
        at = (x + 110 - 20) / 600 * 70
        css += f"@keyframes c{i}{{0%,{at:.0f}%{{opacity:0}}{at + 2:.0f}%,96%{{opacity:1}}100%{{opacity:0}}}}"
        mark = f'class="ck" style="animation-name:c{i}"'
        if pts:
            out.append(f'<g transform="translate({x} {y})"><polygon points="{pts}" fill="{t["panel"]}" stroke="{t["ramp"][2]}" stroke-width="2.5"/>'
                       f'<path {mark} d="M42 46l9 10 18-22" fill="none" stroke="{t["ramp"][2]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>')
        else:
            bow = "0 4 108 86 108 4 0 86"
            out.append(f'<g transform="translate({x} {y})"><polygon points="{bow}" fill="{t["panel"]}" stroke="{t["ramp"][2]}" stroke-width="2.5"/>'
                       f'<g {mark}><polygon points="{bow}" fill="{t["alert"]}" fill-opacity=".35" stroke="{t["alert"]}" stroke-width="3.5"/>'
                       f'<circle cx="54" cy="45" r="11" fill="{t["bg"]}" stroke="{t["alert"]}" stroke-width="4"/></g></g>')
    out.append(f'<g class="sc"><rect x="-10" y="16" width="30" height="236" fill="{t["laser"]}" opacity=".18"/><path d="M20 16V252" stroke="{t["laser"]}" stroke-width="3"/></g>')
    return css, "".join(out)


def road(t):
    """A road-surface polygon and the centerline extracted from it."""
    lines = ["M-20 214C120 206 200 176 300 140S500 70 660 58", "M300 140C330 190 400 214 480 222S600 232 660 230",
             "M196 178C180 120 150 70 160 -10"]
    out = [f'<path d="{d}" fill="none" stroke="{t["ramp"][1]}" stroke-width="58"/>' for d in lines]
    out += [f'<path d="{d}" fill="none" stroke="{t["panel"]}" stroke-width="52"/>' for d in lines]
    out += [f'<path class="ce" pathLength="100" style="animation-delay:{i * .5}s" d="{d}" fill="none" stroke="{t["laser"]}" stroke-width="5" stroke-linecap="round"/>'
            for i, d in enumerate(lines)]
    css = ".ce{stroke-dasharray:100;animation:ce 8s ease-in-out infinite}@keyframes ce{0%,4%{stroke-dashoffset:100}50%,90%{stroke-dashoffset:0;opacity:1}98%{stroke-dashoffset:0;opacity:0}100%{stroke-dashoffset:100;opacity:0}}"
    return css, "".join(out)


def hazard(t):
    """Separate hazard feeds answer one question about one place."""
    cx, cy = 320, 134
    feeds = [("FEMA", 104, 52), ("USGS", 84, 134), ("NWS", 104, 216), ("NOAA", 536, 52), ("NASA", 556, 134), ("NFIP", 536, 216)]
    out = []
    for i, (name, x, y) in enumerate(feeds):
        side = 1 if x < cx else -1
        d = f"M{x + side * 50} {y}C{x + side * 120} {y} {cx - side * 110} {cy} {cx - side * 34} {cy}"
        out.append(f'<path d="{d}" fill="none" stroke="{t["ramp"][0]}" stroke-width="2"/>'
                   f'<path class="fe" pathLength="100" style="animation-delay:{-i * .43:.2f}s" d="{d}" fill="none" stroke="{t["ramp"][4]}" stroke-width="5" stroke-linecap="round"/>'
                   f'<rect x="{x - 50}" y="{y - 24}" width="100" height="48" rx="8" fill="{t["panel"]}"/>'
                   f'<text x="{x}" y="{y + 8}" font-size="23" font-weight="800" text-anchor="middle">{name}</text>')
    out.append(f'<g transform="translate({cx} {cy})"><circle class="pi" r="30" fill="none" stroke="{t["alert"]}" stroke-width="3"/>'
               f'<path d="M0 26C-13 6 -20 -2 -20 -12a20 20 0 0 1 40 0C20 -2 13 6 0 26Z" fill="{t["alert"]}"/><circle cy="-12" r="7.5" fill="{t["bg"]}"/></g>')
    css = (".fe{stroke-dasharray:12 100;stroke-dashoffset:12;animation:fe 2.6s linear infinite}@keyframes fe{from{stroke-dashoffset:12}to{stroke-dashoffset:-100}}"
           ".pi{animation:pi 2.6s ease-out infinite}@keyframes pi{from{transform:scale(.8);opacity:1}to{transform:scale(2.3);opacity:0}}")
    return css, "".join(out)


def fire(t):
    """A susceptibility grid under a power line; the riskiest spans get flagged."""
    rng = random.Random(9)
    size, out, css = 40, [], ".ce{animation:6s ease-in-out infinite alternate}"
    line = lambda x: 176 - 74 * x / W
    for k in range(4):
        css += f"@keyframes g{k}{{from{{opacity:{.6 + .08 * k:.2f}}}to{{opacity:1}}}}"
    for c in range(16):
        for r in range(6):
            x, y = c * size, 11 + r * size
            risk = math.exp(-((c - 10.5) ** 2 / 9 + (r - 2) ** 2 / 3.2)) + .75 * math.exp(-((c - 3.5) ** 2 / 4 + (r - 3.4) ** 2 / 2)) + rng.uniform(0, .16)
            band = min(6, int(risk * 6.4))
            out.append(f'<rect class="ce" style="animation-name:g{rng.randrange(4)};animation-delay:{-rng.uniform(0, 6):.1f}s" x="{x + 1}" y="{y + 1}" width="{size - 2}" height="{size - 2}" fill="{t["ramp"][band]}"/>')
    poles = [40, 140, 240, 340, 440, 540, 620]
    for a, b in zip(poles, poles[1:]):
        out.append(f'<path d="M{a} {line(a) - 34:.0f}Q{(a + b) / 2} {(line(a) + line(b)) / 2 - 12:.0f} {b} {line(b) - 34:.0f}" fill="none" stroke="{t["bg"]}" stroke-width="7"/>'
                   f'<path d="M{a} {line(a) - 34:.0f}Q{(a + b) / 2} {(line(a) + line(b)) / 2 - 12:.0f} {b} {line(b) - 34:.0f}" fill="none" stroke="{t["ink"]}" stroke-width="2.5"/>')
    for i, x in enumerate(poles):
        y = line(x)
        pole = f"M{x} {y + 16:.0f}V{y - 42:.0f}M{x - 12} {y - 34:.0f}h24"
        out.append(f'<path d="{pole}" stroke="{t["bg"]}" stroke-width="9"/><path d="{pole}" stroke="{t["ink"]}" stroke-width="4"/>')
        if x in (140, 440):
            out.append(f'<circle class="pi" style="transform-origin:{x}px {y - 14:.0f}px" cx="{x}" cy="{y - 14:.0f}" r="42" fill="none" stroke="{t["ink"]}" stroke-width="4"/>')
    css += ".pi{animation:pi 2.4s ease-in-out infinite alternate}@keyframes pi{from{transform:scale(.86)}to{transform:scale(1.06)}}"
    return css, "".join(out)


TILES = [
    ("surge-exposure", "SurgeExposure", "Which buildings get wet when", "the surge comes in.", surge),
    ("floodsite", "FloodSite", "Lidar terrain and ponding for", "any Florida site, in the browser.", flood),
    ("geomlint", "geomlint", "Catches broken geometry in CI,", "before it breaks your map.", lint),
    ("road-centerline", "Road-Centerline", "Road polygons in,", "clean centerlines out.", road),
    ("hazard-mcp", "HazardMCP", "Floods, quakes, fires and alerts", "from a single question.", hazard),
    ("wildfire-copilot", "WildfireCopilot", "Ask where a utility's wildfire", "risk is, in plain English.", fire),
]


def tile(t, title, line1, line2, scene):
    css, art = scene(t)
    body = (f'<clipPath id="c"><path d="M0 {SCENE}V14A14 14 0 0 1 14 0H{W - 14}A14 14 0 0 1 {W} 14V{SCENE}Z"/></clipPath>'
            f'<g clip-path="url(#c)">{art}</g><path d="M0 {SCENE}H{W}" stroke="{t["ramp"][0]}" stroke-width="2"/>'
            f'<text x="30" y="308" font-size="35" font-weight="800" letter-spacing="-.5">{title}</text>'
            f'<text class="m" x="30" y="343" font-size="25">{line1}</text><text class="m" x="30" y="373" font-size="25">{line2}</text>')
    return svg(W, H, t, f"{title}: {line1} {line2}", css, body)


def strip(t):
    """Fly, process, map, ship: one line that runs through the whole job."""
    rng = random.Random(3)
    steps = [("Fly", "Drone, GNSS"), ("Process", "PDAL, Python"), ("Map", "ArcGIS, PostGIS"), ("Ship", "AWS, Docker")]
    out = []
    for i, (name, tools) in enumerate(steps):
        x = 50 + i * 290
        out.append(f'<text x="{x}" y="212" font-size="38" font-weight="800" letter-spacing="-.5">{name}</text>'
                   f'<text class="m" x="{x}" y="246" font-size="25">{tools}</text>')
    route = "M50 40H190V66H50V92H190V118H50V144H262"
    out.append(f'<path d="{route}" fill="none" stroke="{t["ramp"][1]}" stroke-width="3" stroke-linejoin="round"/>')
    dots = {}
    for _ in range(520):
        u, v = rng.random(), rng.random()
        z = math.exp(-((u - .55) ** 2 / .035 + (v - .5) ** 2 / .1))
        dots.setdefault(min(6, int(z * 7)), []).append(f"M{340 + u * 170:.1f} {144 - v * 34 - z * 66:.1f}h0")
    out += [f'<path d="{"".join(d)}" stroke="{t["ramp"][b]}" stroke-width="3.4" stroke-linecap="round"/>' for b, d in sorted(dots.items())]
    for i in range(6):
        r = 12 + i * 13
        pts = "L".join(f"{715 + 1.3 * r * (1 + .16 * math.sin(2 * a + 1) + .08 * math.sin(3 * a)) * math.cos(a):.1f} "
                       f"{90 + .68 * r * (1 + .16 * math.sin(2 * a + 1) + .08 * math.sin(3 * a)) * math.sin(a):.1f}"
                       for a in (k / 60 * math.tau for k in range(60)))
        out.append(f'<path d="M{pts}Z" fill="none" stroke="{t["ramp"][6 - i]}" stroke-width="2.5"/>')
    out.append(f'<rect x="920" y="34" width="180" height="112" rx="8" fill="{t["panel"]}" stroke="{t["ink"]}" stroke-width="3"/>'
               f'<path d="M920 58H1100" stroke="{t["ink"]}" stroke-width="3"/><circle cx="936" cy="46" r="3.5" fill="{t["ink"]}"/><circle cx="949" cy="46" r="3.5" fill="{t["ink"]}"/>'
               f'<path d="M934 132l34-34 26 20 38-42 52 40" fill="none" stroke="{t["ramp"][4]}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<path d="M50 166H1150" stroke="{t["ramp"][0]}" stroke-width="3"/>')
    out += [f'<circle cx="{58 + i * 290}" cy="166" r="7" fill="{t["bg"]}" stroke="{t["ramp"][3]}" stroke-width="3"/>' for i in range(4)]
    out.append(f'<circle class="go" cx="58" cy="166" r="8" fill="{t["laser"]}"/>'
               f'<path class="fl" pathLength="100" d="{route}" fill="none" stroke="{t["laser"]}" stroke-width="5" stroke-linecap="round"/>')
    css = (".go{animation:go 9s ease-in-out infinite}@keyframes go{0%,10%{transform:none}30%,36%{transform:translateX(290px)}"
           "56%,62%{transform:translateX(580px)}82%,94%{transform:translateX(870px);opacity:1}98%{transform:translateX(870px);opacity:0}99%{transform:none;opacity:0}100%{transform:none;opacity:1}}"
           ".fl{stroke-dasharray:8 100;stroke-dashoffset:8;animation:fl 4.5s linear infinite}@keyframes fl{from{stroke-dashoffset:8}to{stroke-dashoffset:-100}}")
    label = "From field to table. " + " ".join(f"{n}: {d}." for n, d in steps)
    return svg(1200, 270, t, label, css, "".join(out))


def main():
    for name, theme in THEMES.items():
        for slug, *spec in TILES:
            (ASSETS / f"{slug}-{name}.svg").write_text(tile(theme, *spec), encoding="utf-8")
        (ASSETS / f"field-to-table-{name}.svg").write_text(strip(theme), encoding="utf-8")


if __name__ == "__main__":
    main()
