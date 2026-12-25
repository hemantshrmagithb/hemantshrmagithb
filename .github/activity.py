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
    "light": ("#f5f5f7", "#1d1d1f", "#e4e4e9", "#f8c9b8", "#f59f84", "#ec6a4a", "#c9371f"),
    "dark": ("#16181d", "#f5f5f7", "#262930", "#6b3226", "#a8432c", "#e0593a", "#ff8a66"),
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


def canvas(title, height, colors, css, content, layout=""):
    bg, ink = colors[:2]
    line, sub = ("#33363e", "#a5a7ae") if colors == THEMES["dark"] else ("#dcdce1", "#66666b")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" role="img">
<title>{title}</title>
<style>
text {{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;fill:{ink}}}
.label {{fill:{sub}}}
{layout}
@media (prefers-reduced-motion:no-preference) {{{css}}}
</style>
<rect x="1" y="1" width="998" height="{height-2}" rx="24" fill="{bg}" stroke="{line}" stroke-width="1.5"/>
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
    step = 928 / (1 + max(w for w, _ in cells))
    size = step - 3.4
    height = round(66 + 7 * step)
    last = len(moves) - 1
    # Start partway into the first column so the tail is visible on page load.
    lead = 11
    duration = last * .12
    frames = []
    for i, (x, y) in enumerate(moves):
        if 0 < i < last:
            a, b = moves[i - 1], moves[i + 1]
            if (a[0] + b[0], a[1] + b[1]) == (2*x, 2*y):
                continue
        frames.append(f"{100*i/last:.4f}%{{transform:translate({step*x:.2f}px,{step*y:.2f}px)}}")

    css = f"""
      @keyframes travel {{{"".join(frames)}}}
      .segment {{display:inline; animation:travel {duration:.2f}s linear infinite}}
    """
    parts = []
    for (x, y), count in cells.items():
        timing = ""
        if count:
            # Use a per-cell keyframe so consumed squares stay empty until the loop resets.
            index = eaten[x, y]
            at = 100 * index / last
            css += (f"@keyframes eat{index} {{{at:.4f}%{{fill:{shade(colors,count)}}}"
                    f"{at+.12:.4f}%,99%{{fill:{colors[2]}}}}}\n")
            timing = f' style="animation-name:eat{index}" class="meal"'
        parts.append(f'<rect x="{36+step*x:.2f}" y="{34+step*y:.2f}" width="{size:.2f}" '
                     f'height="{size:.2f}" rx="3.5" fill="{shade(colors,count)}"{timing}/>')
    css += (f".meal {{animation-duration:{duration:.2f}s;animation-delay:{-lead*.12:.2f}s;"
            "animation-timing-function:linear;animation-iteration-count:infinite}")
    parts.append(f'<clipPath id="track"><rect x="3" y="3" width="994" height="{height-6}" rx="23"/></clipPath>')
    parts.append(f'<g clip-path="url(#track)"><g transform="translate({36+size/2:.2f} {34+size/2:.2f})">')
    stripes = ("#ee4f2e", "#e0a83c", "#3f9468", "#3f74bd")
    for i in reversed(range(9)):
        radius = (size + 2 - i*.8) / 2
        fill = stripes[(i-1) % 4] if i else colors[1]
        parts.append(f'<g class="segment" display="none" style="animation-delay:{(i-lead)*.12:.2f}s">'
                     f'<rect x="{-radius:.2f}" y="{-radius:.2f}" width="{2*radius:.2f}" '
                     f'height="{2*radius:.2f}" rx="5" fill="{fill}"/>')
        if i == 0:
            for y in (-3, 3):
                parts.append(f'<circle cx="2" cy="{y}" r="2.2" fill="{colors[0]}"/>')
        parts.append("</g>")
    parts.append("</g></g>")
    return canvas(f"Contribution snake · {period}", height, colors, css, "\n".join(parts))


def city(cells, period, colors):
    """Project each week along the skyline and each weekday towards the viewer."""
    peak = max(cells.values())
    longest = run = 0
    for key in sorted(cells):
        run = run + 1 if cells[key] else 0
        longest = max(longest, run)
    stats = [(sum(cells.values()), "contributions in 12 months"),
             (sum(n > 0 for n in cells.values()), "active days"),
             (longest, "day longest streak"), (peak, "on my best day")]
    step = 888 / (1 + max(w for w, _ in cells))
    width = step * .66
    parts = []
    # Paint the rear rows first. Each building is anchored to its own base.
    for (week, day), count in sorted(cells.items(), key=lambda pair: pair[0][::-1]):
        color = shade(colors, count)
        height = 16 + 150 * sqrt(count / peak) if count else 0
        x, y = 72 + week * step - 5 * day, 300 + day * 12
        parts.append(f'<g transform="translate({x:.1f} {y})" fill="{color}">')
        if count:
            front = .1 if colors == THEMES["light"] else .28
            side = .26 if colors == THEMES["light"] else .55
            parts.append(f'<g class="tower" style="animation-delay:{week*.03+day*.04:.2f}s">')
            wall = f'M0 0v-{height:.1f}h{width:.1f}V0Z'
            edge = f'M{width:.1f} 0v-{height:.1f}l4.5-8v{height:.1f}Z'
            parts.append(f'<path d="{wall} {edge}"/><path d="{wall}" fill="black" opacity="{front}"/>'
                         f'<path d="{edge}" fill="black" opacity="{side}"/>')
            for level in range(9, int(height)-7, 11):
                parts.append(f'<path d="M2.5 {level-height:.1f}h{width-5:.1f}" stroke="white" '
                             'stroke-opacity=".45" stroke-width="3" stroke-dasharray="2.4 2"/>')
        parts.append(f'<path d="M0 {-height:.1f}l4.5-8h{width:.1f}l-4.5 8Z"/>')
        parts.append("</g></g>" if count else "</g>")
    compact = ("Contributions", "Active days", "Best streak", "Best day")
    layout = """
      .short {display:none}
      @media (max-width:600px) {
        .full {display:none}
        .short {display:inline;font-size:32px}
        .total {font-size:58px}
      }"""
    for i, (value, label) in enumerate(stats):
        parts.append(f'<text class="total" x="{44+238*i}" y="70" font-size="46" font-weight="800">{value}</text>'
                     f'<text class="label full" x="{45+238*i}" y="97" font-size="18">{label}</text>'
                     f'<text class="label short" x="{45+238*i}" y="112">{compact[i]}</text>')
    css = """
      @keyframes rise {from {transform:scaleY(0)}}
      .tower {animation:rise .9s cubic-bezier(.2,.9,.3,1.15) backwards}
    """
    title = " · ".join(f"{v} {label}" for v, label in stats)
    return canvas(f"{period} · {title}", 410, colors, css, "\n".join(parts), layout)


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
