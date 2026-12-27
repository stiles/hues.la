"""Build a standalone pixel sunset, a full site preview and header comparisons.

Run python3 studio/header_study.py after python3 studio/print.py.
"""

import json
import re
import shutil
from html import escape
from itertools import groupby
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "output"
REVIEW = OUT / "review"
BANDS = (
    "Golden Hour", "Fruit Cart Mango", "Angels Flight", "Guava Paleta",
    "Valley Crape Myrtle", "Sunset Boulevard", "San Gabriel Mountains",
    "Mount Baldy", "LAPD Helicopter",
)

# The fifth line of each crown meets the trunk.
TALL = """.......#.......
...##..#...##..
.....###.##..#.
..###.####.....
.#########.###.
#...#####.###.#
...##.##.##..#.
..##..#...#....
..#...#...#....
......#........"""

SHORT = """...........
..##.#..#..
....####...
.###.##.##.
#..#####..#
..##.#.##..
..#..#..#..
.....#....."""


def sunset_grid():
    """Return a 64 by 35 grid of palette indices. None is transparent."""
    grid = [[None] * 64 for _ in range(35)]
    for x in range(64):
        # Horizon heights for the three mountain ranges and the foreground.
        ridges = (
            26 - max(0, 6 - abs(x - 16) // 2, 5 - abs(x - 48) // 2, 3 - abs(x - 37) // 2),
            29 - max(0, 4 - abs(x - 5) // 2, 6 - abs(x - 31) // 2, 3 - abs(x - 51) // 2),
            32 - max(0, 3 - abs(x - 20) // 3, 3 - abs(x - 55) // 3),
            34 - max(0, 2 - abs(x - 48) // 5),
        )
        for y in range(35):
            if (x - 31.5) ** 2 + (y - 34.5) ** 2 >= 32**2:
                continue
            grid[y][x] = min(5, (y - 3) // 4)
            for band, height in enumerate(ridges, 5):
                if y >= height:
                    grid[y][x] = band

    def palm(x, y, crown, lean):
        for v in range(y, 35):
            u = x + round(lean * ((v - y) / (35 - y)) ** 1.5)
            grid[v][u] = 8
            if v > y + 7:
                grid[v][u + 1] = 8
        for j, line in enumerate(crown.splitlines()):
            for i, glyph in enumerate(line):
                if glyph == "#":
                    grid[y + j - 4][x + i - len(line) // 2] = 8

    palm(47, 8, TALL, -3)
    palm(34, 17, SHORT, 2)
    return grid


def pixel_sunset(sky):
    # Combine contiguous pixels and emit one SVG path for each color.
    paths = [[] for _ in sky]
    for y, row in enumerate(sunset_grid()):
        x = 0
        for band, run in groupby(row):
            w = len(list(run))
            if band is not None:
                paths[band].append(f"M{x} {y}h{w}v1h-{w}z")
            x += w
    shapes = "".join(f'<path fill="{color}" d="{"".join(d)}"/>' for color, d in zip(sky, paths))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" class="sun" aria-hidden="true" '
        'viewBox="0 0 64 35" shape-rendering="crispEdges">' + shapes + "</svg>"
    )


def ascii_art(sky):
    lines = [
        '              _______            ',
        '          .-:::::::::::-.        ',
        '        .:::::::::::::::::.      ',
        '      .+++++++++++++++++++++.    ',
        '     +++++++++++++++++++++++++   ',
        '    ===========================  ',
        '   ===========/\\================ ',
        '  ##########/  \\###/\\###########',
        ' #####/\\##/    \\#/  \\##/\\######',
        ' ___/  \\/      \\/    \\/  \\_____',
        '/////////////////////////////////',
    ]
    palm = [
        '  \\  |  /  ',
        ' __\\ | /__ ',
        '/   \\|/   \\',
        '  /  |  \\  ',
        ' /   |   \\ ',
        '     |     ',
        '     |     ',
        '     |     ',
        '    /      ',
        '    |      ',
        '    |      ',
    ]
    bands = [1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 7]
    result = []
    for y, line in enumerate(lines):
        for x, char in enumerate(line.ljust(33)):
            glyph = palm[y][x - 18] if 18 <= x < 29 else " "
            band = bands[y]
            if glyph != " ":
                band, char = 8, glyph
            if char != " ":
                result.append(f'<text x="{x * 6}" y="{y * 10 + 9}" fill="{sky[band]}">{escape(char)}</text>')
    return (
        '<svg class="sun" aria-hidden="true" viewBox="0 0 198 111" '
        """style="font:bold 10px 'JetBrains Mono',monospace">""" + "".join(result) + "</svg>"
    )


STYLES = """
<style>
body { padding:0 0 20px }
article {position:relative; margin:0; padding:30px 0 36px; border-bottom:1px solid var(--rule)}
article:last-of-type {border:0}
h3 {font:500 14px/1.3 var(--mono); color:var(--muted);margin:0 0 14px}
h3 span{color:var(--accent);margin-right:12px}
header{position:relative}
nav {display:flex;justify-content:space-between;align-items:center;padding:20px 0;border-bottom:1px solid var(--rule);gap:12px}
nav strong{font-size:20px;letter-spacing:-.03em}
nav button{padding:8px 12px;color:var(--muted);font-size:14px}
nav button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-radius:4px}
.poster header p{display:none}
.poster h1{font-size:min(8.4vw,130px)}
.poster header .sun{width:15.4%;margin:0;align-self:center}
.poster .number{display:block;font:1.45vw var(--mono);color:var(--muted);align-self:flex-end;margin-bottom:1.5%}
.number {display:none}
@media(max-width:620px) {
  article {padding:22px 0}
  .sun {top:0;right:0}
  nav strong{font-size:16px}
  h3 {font-size:12px}
}
</style>
"""
BUTTONS = '''<script>
const buttons=document.querySelectorAll('nav button');
buttons.forEach((b,i)=>b.onclick=()=>{
  buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
  document.body.classList.toggle('poster',i===1);
});
</script></body></html>'''


def main():
    html = (OUT / "site/index.html").read_text()
    colors = {r["name"]: r["hex"] for r in json.loads((OUT / "package/colors.json").read_text())}
    sky = [colors[name] for name in BANDS]
    header = re.search("<header>.*?</header>", html, re.S)[0]
    original = re.search('<svg class="sun".*?</svg>', header, re.S)[0]
    pixel = pixel_sunset(sky)
    REVIEW.mkdir(parents=True, exist_ok=True)
    (REVIEW / "pixel-sunset.svg").write_text(pixel + "\n")
    preview = REVIEW / "pixel-site"
    preview.mkdir(exist_ok=True)
    (preview / "index.html").write_text(html.replace(original, pixel))
    for file in ("los-angeles.css", "los-angeles.pdf"):
        shutil.copyfile(OUT / "site" / file, preview / file)

    intro = html[:html.index("<header>")].replace("</head>", STYLES + "</head>")
    intro = re.sub("<title>.*?</title>", "<title>Header studies · los-angeles.css</title>", intro)
    intro += (
        '<nav><strong>Header studies</strong><div><button aria-pressed="true">Website</button>'
        '<button aria-pressed="false">Poster</button></div></nav>'
    )
    variants = [
        ("Pixel sunset", pixel),
        ("ASCII sunset", ascii_art(sky)),
        ("Type only", '<span class="number">75 colors</span>'),
        ("Current website", original),
    ]
    for i, (label, svg) in enumerate(variants, 1):
        intro += f"<article><h3><span>0{i}</span>{label}</h3>" + header.replace(original, svg) + "</article>"
    (REVIEW / "headers.html").write_text(intro + BUTTONS)


if __name__ == "__main__":
    main()
