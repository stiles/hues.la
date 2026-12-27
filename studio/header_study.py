"""Compare the main website header with ASCII and type-only alternatives.

Run python3 studio/header_study.py after python3 studio/print.py.
"""

import json
import re
from html import escape
from pathlib import Path

if __package__:
    from .sunset import BANDS
else:
    from sunset import BANDS

OUT = Path(__file__).resolve().parents[1] / "output"
REVIEW = OUT / "review"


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
    pixel = re.search('<svg [^>]*class="sun".*?</svg>', header, re.S)[0]
    REVIEW.mkdir(parents=True, exist_ok=True)
    intro = html[:html.index("<header>")].replace("</head>", STYLES + "</head>")
    intro = re.sub("<title>.*?</title>", "<title>Header studies · los-angeles.css</title>", intro)
    intro += (
        '<nav><strong>Header studies</strong><div><button aria-pressed="true">Website</button>'
        '<button aria-pressed="false">Poster</button></div></nav>'
    )
    variants = [
        ("Pixel sunset · Main site", pixel),
        ("ASCII sunset", ascii_art(sky)),
        ("Type only", '<span class="number">75 colors</span>'),
    ]
    for i, (label, svg) in enumerate(variants, 1):
        intro += f"<article><h3><span>0{i}</span>{label}</h3>" + header.replace(pixel, svg) + "</article>"
    (REVIEW / "headers.html").write_text(intro + BUTTONS)


if __name__ == "__main__":
    main()
