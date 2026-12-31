"""Draws the profile header (contributions as surveyed terrain) and the map legend.

Usage: python scripts/terrain.py OUT_DIR [--calendar FILE]
Reads the last 12 months from the GitHub API (needs GITHUB_TOKEN), or from a
JSON file of [["2026-01-01", 3], ...] for local work.
"""
import argparse
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter

from theme import THEMES, svg

LOGIN = os.environ.get("PROFILE_LOGIN", "DBishal13")
W, H = 1200, 600
X0, DX, SKEW = 40, 1010, 110          # plan extent and oblique offset
Y0, DEPTH, RELIEF = 525, 140, 185     # front edge, depth, tallest peak
NU, NV = 430, 136                     # surface samples: along weeks, across weekdays
STRIPS = 48                           # columns revealed one by one behind the drone
SWEEP = 11                            # seconds per pass


def fetch_calendar():
    query = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar"
             "{weeks{contributionDays{date contributionCount}}}}}}")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def surface(counts, first_weekday):
    weeks = -(-(len(counts) + first_weekday) // 7)
    grid = np.zeros(weeks * 7)
    grid[first_weekday:first_weekday + len(counts)] = np.sqrt(counts)
    padded = np.pad(grid.reshape(weeks, 7), 2)
    spline = RectBivariateSpline(np.arange(-2, weeks + 2), np.arange(-2, 9), padded)
    z = spline(np.linspace(-1, weeks, NU), np.linspace(-1.2, 7.2, NV))
    z = np.clip(gaussian_filter(z, (1.9, 3.4)), 0, None)
    return z / max(z.max(), 1e-9), weeks


def project(iu, iv, z):
    t = iv / (NV - 1)
    return X0 + DX * iu / (NU - 1) + SKEW * t, Y0 - DEPTH * t - RELIEF * z


def point_cloud(z):
    """Points that face the viewer, grouped by reveal strip and elevation band."""
    rng = np.random.default_rng(4)
    horizon = np.full(W + 4, 9e9)
    cells = {}
    for iv in range(NV):
        row = horizon.copy()
        for iu in range(NU):
            h = z[iu, iv]
            x, y = project(iu, iv, h)
            xi = int(x)
            row[max(0, xi - 1):xi + 3] = np.minimum(row[max(0, xi - 1):xi + 3], y)
            keep = .17 if h < .02 else min(1, .3 + 1.1 * h)
            if y < horizon[xi] - .4 and rng.random() < keep:
                band = min(7, int(h ** .8 * 8))
                strip = min(STRIPS - 1, int((x - X0) / (DX + SKEW) * STRIPS))
                cells.setdefault((strip, band), []).append(
                    (x + rng.uniform(-.7, .7), y + rng.uniform(-.7, .7)))
        horizon = np.minimum(horizon, row)
    return cells, horizon


def week_x(index, weeks):
    return X0 + DX * (index / 7 + 1) / (weeks + 1)


def header(theme, dates, counts, first_weekday, z, weeks, cells, skyline):
    total = sum(counts)
    xs = np.linspace(X0 + 20, X0 + DX + SKEW - 30, 60)
    ys = np.array([skyline[max(0, int(x) - 70):int(x) + 70].min() for x in xs])
    ys = np.convolve(np.pad(ys, 4, mode="edge"), np.ones(9) / 9, "valid") - 62
    ys = np.maximum(ys, np.where(xs < 690, 212, 60))   # stay clear of the name
    flight = "".join(f"{i / 59 * 100:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}"
                     for i, (x, y) in enumerate(zip(xs, ys)))
    css = (
        ".p path{fill:none;stroke-width:2;stroke-linecap:round}.p g{animation:r .9s ease-out both}"
        "@keyframes r{from{opacity:0;transform:translateY(14px)}}"
        f".d{{transform:translate({xs[33]:.0f}px,{ys[33]:.0f}px);animation:f {SWEEP}s linear infinite alternate}}@keyframes f{{{flight}}}"
        ".q{animation:s .16s linear infinite alternate}@keyframes s{to{transform:scaleX(.25)}}"
        ".l{animation:k 1.1s ease-in-out infinite alternate}"
        "@keyframes k{from{transform:rotate(-9deg)}to{transform:rotate(9deg)}}.w{animation:r .8s ease-out both}"
    )
    out = ['<g class="p">']
    for strip in range(STRIPS):
        paths = "".join(
            f'<path stroke="{theme["ramp"][band]}" d="'
            + "".join(f"M{x:.1f} {y:.1f}h0" for x, y in cells[strip, band]) + '"/>'
            for band in range(8) if (strip, band) in cells)
        if paths:
            out.append(f'<g style="animation-delay:{(strip + .5) / STRIPS * SWEEP:.2f}s">{paths}</g>')
    out.append("</g>")
    for i, day in enumerate(dates):
        if day.day == 1:
            x = week_x(i + first_weekday, weeks)
            out.append(f'<path d="M{x:.0f} 541v8" stroke="{theme["mut"]}"/>'
                       f'<text class="m" x="{x:.0f}" y="571" font-size="17">{day:%b}</text>')
    if total:
        best = int(np.argmax(counts))
        week, weekday = divmod(best + first_weekday, 7)
        iu = round((week + 1) / (weeks + 1) * (NU - 1))
        iv = round((weekday + 1.2) / 8.4 * (NV - 1))
        u0, v0 = max(0, iu - 6), max(0, iv - 14)
        window = z[u0:iu + 7, v0:iv + 15]
        du, dv = np.unravel_index(window.argmax(), window.shape)
        x, y = project(u0 + du, v0 + dv, z[u0 + du, v0 + dv])
        tx = min(max(x, 100), W - 100)
        out.append(f'<g class="w" style="animation-delay:{(x - X0) / (DX + SKEW) * SWEEP + .6:.1f}s">'
                   f'<path d="M{x:.0f} {y - 4:.0f}v-12" stroke="{theme["ink"]}"/>'
                   f'<text x="{tx:.0f}" y="{y - 22:.0f}" font-size="18" text-anchor="middle">'
                   f"{counts[best]} on {dates[best]:%b} {dates[best].day}</text></g>")
    out.append(
        '<text x="48" y="100" font-size="70" font-weight="800" letter-spacing="-1.5">Bishal Dhungana</text>'
        '<text x="50" y="142" font-size="26">GIS developer. I fly it, map it and build the software.</text>'
        f'<text class="m" x="50" y="174" font-size="18">This terrain is my last 12 months on GitHub: {total:,} contributions.</text>'
        f'<g class="d"><g class="l"><path d="M0 6L-15 74H15Z" fill="{theme["laser"]}" opacity=".28"/>'
        f'<path d="M0 6V74" stroke="{theme["laser"]}" stroke-width="1.5"/></g>'
        f'<g stroke="{theme["ink"]}" stroke-width="3" stroke-linecap="round" fill="{theme["ink"]}">'
        '<path d="M-22-5L-8 0H8L22-5M-22-5V-10M22-5V-10M-9 3l-5 8M9 3l5 8" fill="none"/>'
        f'<rect x="-9" y="-5" width="18" height="9" rx="3" stroke="none"/><circle cy="6" r="3.4" stroke="none" fill="{theme["laser"]}"/>'
        '<g transform="translate(-22 -11)"><path class="q" d="M-13 0H13" stroke-width="2"/></g>'
        '<g transform="translate(22 -11)"><path class="q" d="M-13 0H13" stroke-width="2"/></g></g></g>')
    label = (f"Bishal Dhungana, GIS developer. A drone surveys terrain built from {total:,} "
             "GitHub contributions over the last 12 months.")
    return svg(W, H, theme, label, css, "".join(out))


def legend(theme, counts, weeks, surveyed):
    unit = DX / (weeks + 1) * 4
    bar = "".join(
        f'<rect x="{50 + i * unit:.1f}" y="44" width="{unit:.1f}" height="9" '
        f'fill="{theme["ink"] if i % 2 == 0 else theme["bg"]}" stroke="{theme["ink"]}" stroke-width="1.5"/>'
        for i in range(3))
    ticks = "".join(f'<text class="m" x="{50 + i * unit:.1f}" y="78" font-size="18" text-anchor="middle">{i * 4}</text>'
                    for i in range(4))
    ramp = "".join(f'<rect x="{520 + i * 30}" y="42" width="30" height="13" fill="{c}"/>'
                   for i, c in enumerate(theme["ramp"]))
    body = (
        bar + ticks + f'<text class="m" x="{50 + 3 * unit + 18:.0f}" y="78" font-size="18">weeks</text>' + ramp
        + '<text class="m" x="520" y="78" font-size="18">0</text>'
        f'<text class="m" x="760" y="78" font-size="18" text-anchor="end">{max(counts)} contributions a day</text>'
        f'<text x="1070" y="50" font-size="20" text-anchor="end">Last surveyed</text>'
        f'<text class="m" x="1070" y="78" font-size="18" text-anchor="end">{surveyed:%b} {surveyed.day}, {surveyed.year}</text>'
        f'<path d="M1130 24l13 52-13-9-13 9z" fill="none" stroke="{theme["ink"]}" stroke-width="2" stroke-linejoin="round"/>'
        f'<path d="M1130 24l13 52-13-9z" fill="{theme["ink"]}"/>'
        '<text x="1130" y="98" font-size="18" font-weight="800" text-anchor="middle">N</text>')
    return svg(W, 110, theme, f"Map legend. Last surveyed {surveyed:%b} {surveyed.day}, {surveyed.year}.", "", body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--calendar", type=Path)
    args = parser.parse_args()
    days = json.loads(args.calendar.read_text()) if args.calendar else fetch_calendar()
    dates = [dt.date.fromisoformat(d) for d, _ in days]
    counts = [int(c) for _, c in days]
    first_weekday = (dates[0].weekday() + 1) % 7      # GitHub weeks start on Sunday
    z, weeks = surface(counts, first_weekday)
    cells, skyline = point_cloud(z)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (args.out / f"terrain-{name}.svg").write_text(
            header(theme, dates, counts, first_weekday, z, weeks, cells, skyline), encoding="utf-8")
        (args.out / f"legend-{name}.svg").write_text(
            legend(theme, counts, weeks, dates[-1]), encoding="utf-8")
    print(f"Drew {sum(counts):,} contributions, {dates[0]} to {dates[-1]}")


if __name__ == "__main__":
    main()
