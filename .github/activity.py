"""Draw both profile animations from a single GitHub GraphQL response."""
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET

QUERY = """query {
  user(login: "hemantshrmagithb") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""

THEMES = {
    "light": ("#f5f6fa", "#19203a", "#dae1ee", "#ffb774", "#f87643", "#df4026", "#a12242"),
    "dark": ("#1a1e2b", "#fff1dc", "#343c55", "#b34446", "#fc6944", "#ffad61", "#ffe4a9"),
}


def calendar_data(result):
    if result.get("errors"):
        raise ValueError("Incomplete GitHub response")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
    start = date.fromisoformat(days[0]["date"])
    offset = (start.weekday() + 1) % 7
    cells = {}
    for i, day in enumerate(days):
        count = day["contributionCount"]
        if day["date"] != (start + timedelta(days=i)).isoformat() or type(count) is not int or count < 0:
            raise ValueError("Invalid contribution day")
        cells[divmod(i + offset, 7)] = count
    if not 365 <= len(cells) <= 371 or sum(cells.values()) != calendar["totalContributions"]:
        raise ValueError("Calendar is incomplete")
    return cells, f'{start} – {days[-1]["date"]}'


def canvas(title, height, bg, css, content):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 {height}" width="1080" height="{height}">
<title>{title}</title>
<style>@media (prefers-reduced-motion:no-preference) {{{css}}}</style>
<rect width="1080" height="{height}" rx="26" fill="{bg}"/>
{content}
</svg>
"""


def shade(colors, count):
    return colors[2 + sum(count >= threshold for threshold in (1, 3, 6, 10))]


def route(cells):
    """Visit active squares in week order, moving one grid step at a time."""
    x, y = -2, 3
    moves = [(x, y)]
    eaten = {}
    for col in range(max(c for c, _ in cells) + 1):
        rows = [row for row in range(7) if cells.get((col, row))]
        if not rows:
            continue
        if abs(rows[-1] - y) < abs(rows[0] - y):
            rows.reverse()
        while x < col:
            x += 1
            moves.append((x, y))
        for row in rows:
            while y != row:
                y += 1 if y < row else -1
                moves.append((x, y))
            eaten[x, y] = len(moves) - 1
    moves.extend((j, y) for j in range(x + 1, col + 11))
    return moves, eaten


def snake(cells, period, colors):
    moves, eaten = route(cells)
    left = 540 - 9 * max(x for x, _ in cells)
    parts = []
    # Each occupied cell fades as the head passes it. All return before the next lap.
    for (x, y), count in cells.items():
        timing = ""
        if count:
            delay = 24 * (.86 * eaten[x, y] / (len(moves) - 1) - .90)
            timing = f' class="cell" style="animation-delay:{delay:.3f}s"'
        parts.append(f'<rect x="{left + 18*x - 7}" y="{31 + 18*y}" width="14" height="14" '
                     f'rx="4" fill="{shade(colors, count)}"{timing}/>')
    path = "M" + " ".join(f"{left+18*x},{38+18*y}" for x, y in moves)
    css = f"""
    @keyframes eat {{0%,90%,100% {{opacity:1}} 91%,99% {{opacity:.12}}}}
    @keyframes slide {{0% {{offset-distance:0%}} 86%,100% {{offset-distance:100%}}}}
    @supports (offset-path:path("M0 0L1 1")) {{
      .cell {{animation:eat 24s linear infinite}}
      .segment {{display:inline;offset-path:path("{path}");offset-anchor:0px 0px;
                animation:slide 24s linear infinite}}
    }}"""
    for i in reversed(range(7)):
        delay = 24 * .86 * i / (len(moves) - 1)
        parts.append(f'<g class="segment" display="none" style="animation-delay:{delay:.3f}s">'
                     f'<rect x="-8" y="-8" width="16" height="16" rx="5" '
                     f'fill="{colors[1] if i == 0 else "#3984fd"}" opacity="{1-i*.11:.2f}"/>')
        if i == 0:
            parts.append(f'<path d="M3-4v1m0 6v1" stroke="{colors[0]}" stroke-width="3"/>')
        parts.append("</g>")
    return canvas(f"Contribution snake · {period}", 184, colors[0], css, "\n".join(parts))


def city(cells, period, colors):
    # Fold 53 weeks into four districts to keep both isometric axes legible.
    blocks = []
    for (week, day), count in cells.items():
        district, col = divmod(week, 14)
        x, y = col * 2, day + district * 8
        blocks.append((x + y, x - y, count))
    peak = max(cells.values()) or 1
    parts = []
    for depth, side, count in sorted(blocks):
        x, y = 572 + side * 17, 137 + depth * 8
        h = round(9 + 99 * sqrt(count / peak)) if count else 0
        parts.append(f'<g transform="translate({x} {y})" fill="{shade(colors, count)}">')
        if h:
            parts.append(f'<g class="tower" style="animation-delay:{depth*.022:.3f}s">'
                         f'<path d="M-23 4v{-h}l30 14v{h}Z M7 18v{-h}l16-8v{h}Z"/>'
                         f'<path d="M-23 4v{-h}l30 14v{h}Z" fill="#311b43" opacity=".2"/>'
                         f'<path d="M7 18v{-h}l16-8v{h}Z" fill="#301929" opacity=".4"/>')
            for level in range(13, h - 3, 11):
                parts.append(f'<path d="M-17 {12-level}l3 1m5 3l3 1m5 2l3 1" '
                             'stroke="#fff6bf" stroke-width="2.2" opacity=".85"/>')
        parts.append(f'<path d="M-23 {4-h}l16-8 30 14-16 8Z"/>')
        parts.append("</g></g>" if h else "</g>")
    css = """
      @keyframes rise {from {transform:scaleY(.72)} to {transform:scaleY(1)}}
      .tower {animation:rise 1.2s cubic-bezier(.2,.8,.2,1) backwards}
    """
    return canvas(f"{sum(cells.values())} contributions · {period}", 632, colors[0], css, "\n".join(parts))


def generate(data, target):
    cells, period = calendar_data(data)
    graphics = {}
    for theme, colors in THEMES.items():
        for draw in (snake, city):
            svg = draw(cells, period, colors)
            ET.fromstring(svg)
            graphics[target / f"{draw.__name__}-{theme}.svg"] = svg
    for path, svg in graphics.items():
        path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    if "--query" in sys.argv:
        print(QUERY)
    else:
        generate(json.load(sys.stdin), Path(__file__).resolve().parents[1] / "assets")
