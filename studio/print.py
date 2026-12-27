"""Build the Los Angeles prints, postcard fronts, website, and CSS package from colors.csv.

Usage:
  python3 studio/print.py             # Build prints, 72/300-DPI PNGs, comparison, and web files
  python3 studio/print.py --previews  # Build PDFs, 72-DPI previews, and web files (skip 300-DPI PNGs)
  python3 studio/print.py --web       # Build website and npm package only (stdlib only, no fonts/Poppler)

Print rendering requires Python 3.11+ on macOS with reportlab, pypdf,
JetBrainsMono-Regular.ttf and JetBrainsMono-Medium.ttf in ~/Library/Fonts,
and Poppler's pdftocairo for PNG previews.
"""

import argparse
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path
from subprocess import run

if __package__:
    from .palette import CSV_PATH, load_palette
    from .web import BRAKES, CARDS, OUT, STUDIO, build_web
else:
    from palette import CSV_PATH, load_palette
    from web import BRAKES, CARDS, OUT, STUDIO, build_web

W, H = 20 * 72, 30 * 72
WHITE, INK = "#FFFFFF", "#191C1B"
PAPER = "#FAF8F3"
ACCENT = "#D9482F"
ICC_PROFILE = Path("/System/Library/ColorSync/Profiles/sRGB Profile.icc")


@lru_cache(maxsize=1)
def _print_libs():
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import (
            ArrayObject,
            DecodedStreamObject,
            DictionaryObject,
            NameObject,
            NumberObject,
        )
        from reportlab.lib.colors import HexColor
        from reportlab.pdfbase import pdfmetrics as fonts
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen.canvas import Canvas
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"Missing print dependency ({exc.name}). Run with .venv/bin/python or install from pyproject.toml, "
            "or pass --web to rebuild only the site and package."
        ) from None
    return {
        "PdfReader": PdfReader,
        "PdfWriter": PdfWriter,
        "ArrayObject": ArrayObject,
        "DecodedStreamObject": DecodedStreamObject,
        "DictionaryObject": DictionaryObject,
        "NameObject": NameObject,
        "NumberObject": NumberObject,
        "HexColor": HexColor,
        "fonts": fonts,
        "TTFont": TTFont,
        "Canvas": Canvas,
    }


@lru_cache(maxsize=1)
def _icc_bytes():
    if not ICC_PROFILE.exists():
        raise FileNotFoundError(f"Required macOS sRGB ICC profile not found: {ICC_PROFILE}")
    return ICC_PROFILE.read_bytes()


def _require_pdftocairo():
    if shutil.which("pdftocairo") is None:
        raise FileNotFoundError(
            "Poppler's pdftocairo was not found on PATH. Install poppler (e.g. `brew install poppler`)."
        )


def register_fonts():
    libs = _print_libs()
    fonts, TTFont = libs["fonts"], libs["TTFont"]
    mac = Path("/System/Library/Fonts")
    specs = [
        ("Grotesk", mac / "HelveticaNeue.ttc", 10),
        ("Bold", mac / "HelveticaNeue.ttc", 1),
        ("Roman", mac / "Supplemental/Bodoni 72.ttc", 0),
        ("Italic", mac / "Supplemental/Bodoni 72.ttc", 1),
        ("Display", mac / "Supplemental/Bodoni 72.ttc", 2),
        ("Mono", Path.home() / "Library/Fonts/JetBrainsMono-Regular.ttf", 0),
        ("MonoMedium", Path.home() / "Library/Fonts/JetBrainsMono-Medium.ttf", 0),
    ]
    missing = [str(file) for _, file, _ in specs if not file.exists()]
    if missing:
        raise FileNotFoundError(f"Required font file(s) not found: {', '.join(sorted(set(missing)))}")
    for family, file, face in specs:
        fonts.registerFont(TTFont(family, str(file), subfontIndex=face))


def rect(c, x, y, w, h, color):
    HexColor = _print_libs()["HexColor"]
    c.setFillColor(HexColor(color))
    c.rect(x, H - y - h, w, h, stroke=0, fill=1)


def circle(c, x, y, r, color):
    HexColor = _print_libs()["HexColor"]
    c.setFillColor(HexColor(color))
    c.circle(x, H - y, r, stroke=0, fill=1)


def line(c, x, y, a, b, width, color):
    HexColor = _print_libs()["HexColor"]
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.line(x, H - y, a, H - b)


def width(text, font, size, tracking=0):
    fonts = _print_libs()["fonts"]
    return fonts.stringWidth(text, font, size) + tracking * (len(text) - 1)


def label(c, text, x, y, font, size, color=INK, tracking=0, align="left", limit=None):
    HexColor = _print_libs()["HexColor"]
    length = width(text, font, size, tracking)
    if limit is not None and length > limit + 0.01:
        raise ValueError(f"{text} is {length:.1f} pt wide, limit {limit:.1f}")
    x -= length * {"left": 0, "center": 0.5, "right": 1}[align]
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    c.drawString(x, H - y, text, charSpace=tracking)


def split_name(name, font, size, w, track=0):
    if width(name, font, size, track) <= w or " " not in name:
        return [name]
    words = name.split()
    candidates = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return min(candidates, key=lambda pair: max(width(t, font, size, track) for t in pair))


def type_color(bg):
    values = [int(bg[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    light = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]
    luminance = sum(v * w for v, w in zip(light, (0.2126, 0.7152, 0.0722)))
    return WHITE if luminance < 0.185 else "#090B0C"


def striated_sun(c, x, y, radius, colors):
    # Clip the bands to a semicircle so each stripe retains a true circular edge.
    c.saveState()
    clip = c.beginPath()
    clip.circle(x, H - y, radius)
    c.clipPath(clip, stroke=0, fill=0)
    height = radius / len(colors)
    for i, color in enumerate(colors):
        rect(c, x - radius, y - radius + height * i, 2 * radius, height + 0.1, color)
    c.restoreState()


# Each column fades from the pale shades down to the most saturated ones.
FIELD = [
    ["Union Station", "Trompo al Pastor", "Pink Conchas", "June Gloom", "Salt Air"],
    ["Dockweiler Beach", "Sodium Lights", "Guava Paleta", "San Pedro", "Lifeguard Towers"],
    ["Golden Hour", "California Poppies", "Piñata District", "Santa Monica Pier", "South Seas"],
    ["Leimert Park", "Angels Flight", "Valley Crape Myrtle", "Jacaranda", "Watts Towers"],
    ["Taco Truck", "Paco’s Tacos", "Crenshaw Boulevard", "Dodger Stadium", "Echo Park Lake"],
    ["Tehrangeles Saffron", "Koreatown", "Lakers Purple", "Mount Baldy", "Palos Verdes"],
]


def field(c, palette):
    colors = palette.colors
    rect(c, 0, 0, W, H, PAPER)
    edge, gap = 80, 9
    w, h = (W - 2 * edge - 4 * gap) / 5, (1840 - edge - 5 * gap) / 6
    for i, row in enumerate(FIELD):
        for j, name in enumerate(row):
            x, y = edge + j * (w + gap), edge + i * (h + gap)
            color = colors[name]
            fg = type_color(color)
            rect(c, x, y, w, h, color)
            lines = split_name(name, "Grotesk", 22, w - 34, -0.4)
            for n, txt in enumerate(lines):
                label(c, txt, x + 17, y + 35 + 25 * n, "Grotesk", 22, fg, -0.4, limit=w - 34)
            label(c, color, x + 17, y + 37 + 25 * len(lines), "Mono", 16, fg, 0.3)
    label(c, "Los Angeles", edge - 10, 2047, "Bold", 167, INK, -8, limit=1020)
    striated_sun(
        c,
        W - edge - 118,
        2047,
        118,
        [
            colors[n]
            for n in (
                "Golden Hour",
                "Fruit Cart Mango",
                "Angels Flight",
                "Paco’s Tacos",
                "Valley Crape Myrtle",
                "Jacaranda",
                "Mount Baldy",
            )
        ],
    )


STRIPS = {
    "Daytime": [
        "June Gloom",
        "Union Station",
        "Mexican Fan Palm",
        "Baldwin Hills",
        "Sawtelle",
        "Echo Park Lake",
        "Venice Beach",
    ],
    "Golden Hour": [
        "Dockweiler Beach",
        "Golden Hour",
        "California Poppies",
        "Angels Flight",
        "Guava Paleta",
        "Valley Crape Myrtle",
        "Sunset Boulevard",
    ],
    "After Dark": [
        "City Hall",
        "LAX Pylons",
        "Dodger Blue",
        "Lakers Purple",
        "Sixth Street Bridge",
        "Port of LA",
        "LAPD Helicopter",
    ],
}


def sky_symbol(c, x, y, column):
    if column == 0:
        circle(c, x, y, 11, INK)
        for i in range(12):
            s, t = cos(i * pi / 6), sin(i * pi / 6)
            line(c, x + 15 * s, y + 15 * t, x + 23 * s, y + 23 * t, 2.25, INK)
    elif column == 1:
        circle(c, x, y + 4, 16, INK)
        rect(c, x - 20, y + 4, 40, 17, WHITE)
        line(c, x - 23, y + 4, x + 23, y + 4, 2.25, INK)
        line(c, x - 15, y + 10, x + 15, y + 10, 2.25, INK)
        line(c, x - 8, y + 16, x + 8, y + 16, 2.25, INK)
    else:
        circle(c, x - 2, y + 1, 19, INK)
        circle(c, x + 6, y - 6, 17, WHITE)
        line(c, x + 12, y - 14, x + 12, y - 2, 2, INK)
        line(c, x + 6, y - 8, x + 18, y - 8, 2, INK)


def strips(c, palette):
    colors = palette.colors
    rect(c, 0, 0, W, H, "#ECE9E1")
    title = [("Los Angeles", "Roman", -3.5), (" in ", "Italic", -3), ("Color", "Roman", -3.5)]
    fs = 139
    cursor = (W - sum(width(t, f, fs, k) for t, f, k in title)) / 2
    for t, f, k in title:
        label(c, t, cursor, 199, f, fs, INK, k)
        cursor += width(t, f, fs, k)
    edge, gap, inset = 77, 31, 23
    w = (W - 2 * edge - 2 * gap) / 3
    for col, (group, names) in enumerate(STRIPS.items()):
        x = edge + col * (w + gap)
        rect(c, x, 297, w, 1786, WHITE)
        label(c, group, x + inset, 375, "Grotesk", 41, INK, -1.6)
        sky_symbol(c, x + w - inset - 24, 360, col)
        for i, name in enumerate(names):
            y = 421 + 236 * i
            rect(c, x + inset, y, w - 2 * inset, 176, colors[name])
            label(c, name, x + inset, y + 205, "Grotesk", 19.5, INK, -0.3, limit=w - 2 * inset - 100)
            label(c, colors[name], x + w - inset, y + 205, "Mono", 16, "#424446", align="right")


def atlas(c, palette, *, light=False, variables=False):
    colors = palette.colors
    if light:
        bg, fg, muted, rule = PAPER, INK, "#525961", "#A6A8A7"
        accent = ACCENT
    else:
        bg, fg, muted, rule = "#11151B", "#FBF8EF", "#C0C6CB", "#6E757B"
        accent = colors["Guava Paleta"]
    rect(c, 0, 0, W, H, bg)
    edge, gap = 74, 18
    w = (W - edge * 2 - 4 * gap) / 5
    label(c, "los-angeles", edge - 5, 159, "Bold", 121, fg, -5)
    label(
        c,
        ".css",
        edge - 5 + width("los-angeles", "Bold", 121, -5),
        159,
        "Bold",
        121,
        accent,
        -5,
    )
    label(c, "75 colors", W - edge, 156, "Mono", 20, muted, align="right")
    for idx, (group, names) in enumerate(palette.groups.items()):
        y0 = 263 + 635 * idx
        label(c, group, edge, y0, "Grotesk", 32, fg, -0.8)
        line(c, edge + width(group, "Grotesk", 32, -0.8) + 20, y0 - 10, W - edge, y0 - 10, 0.95, rule)
        for n, name in enumerate(names):
            x, y = edge + n % 5 * (w + gap), y0 + 22 + n // 5 * 111
            rect(c, x, y, w, 67, colors[name])
            text = palette.variables[name] if variables else name
            font = "MonoMedium" if variables else "Grotesk"
            fs = min(14.6 if variables else 16.5, (w - 71 + 0.23 * (len(text) - 1)) / width(text, font, 1))
            label(c, text, x, y + 89, font, fs, fg, -0.23, limit=w - 71)
            label(c, colors[name], x + w, y + 89, "Mono", 13.4, muted, align="right")


def atlas_light(c, palette):
    atlas(c, palette, light=True)


def atlas_variables(c, palette):
    atlas(c, palette, light=True, variables=True)


def export(stem, title, pages, *, out_dir=OUT, size=(W, H), raster_jobs=None, resolutions=(72, 300)):
    """Embed the Mac sRGB profile as the default RGB space, leaving swatches vector."""
    libs = _print_libs()
    Canvas = libs["Canvas"]
    PdfReader, PdfWriter = libs["PdfReader"], libs["PdfWriter"]
    ArrayObject, DecodedStreamObject = libs["ArrayObject"], libs["DecodedStreamObject"]
    DictionaryObject, NameObject, NumberObject = (
        libs["DictionaryObject"],
        libs["NameObject"],
        libs["NumberObject"],
    )

    buf = BytesIO()
    c = Canvas(buf, pagesize=size, initialFontName="Grotesk", invariant=1, pageCompression=1)
    for render in pages:
        c.saveState()
        c.translate(0, size[1] - H)
        render(c)
        c.restoreState()
        c.showPage()
    c.save()

    result = PdfWriter()
    result.add_metadata({"/Title": title, "/Creator": "Los Angeles color collection"})
    profile = DecodedStreamObject()
    profile.set_data(_icc_bytes())
    profile[NameObject("/N")] = NumberObject(3)
    profile[NameObject("/Alternate")] = NameObject("/DeviceRGB")
    icc = result._add_object(profile)
    for page in PdfReader(buf).pages:
        page = result.add_page(page)
        resources = page["/Resources"]
        colorspaces = resources.get("/ColorSpace")
        if colorspaces is None:
            colorspaces = DictionaryObject()
            resources[NameObject("/ColorSpace")] = colorspaces
        colorspaces[NameObject("/DefaultRGB")] = ArrayObject([NameObject("/ICCBased"), icc])

    target = out_dir / "pdf" / (stem + ".pdf")
    result.write(target)
    if size == (W, H) and resolutions:
        folders = {72: out_dir / "previews", 300: out_dir / "png-300dpi"}
        for res in resolutions:
            cmd = [
                "pdftocairo",
                "-singlefile",
                "-png",
                "-r",
                str(res),
                str(target),
                str(folders[res] / stem),
            ]
            if raster_jobs is not None:
                raster_jobs.append(cmd)
            else:
                run(cmd, check=True)


def shape(c, color, *points, stroke=0):
    HexColor = _print_libs()["HexColor"]
    path = c.beginPath()
    path.moveTo(points[0][0], H - points[0][1])
    for p in points[1:]:
        if len(p) == 2:
            path.lineTo(p[0], H - p[1])
        else:
            path.curveTo(p[0], H - p[1], p[2], H - p[3], p[4], H - p[5])
    if stroke:
        c.setLineWidth(stroke)
        c.setStrokeColor(HexColor(color))
        c.drawPath(path, fill=0, stroke=1)
    else:
        path.close()
        c.setFillColor(HexColor(color))
        c.drawPath(path, fill=1, stroke=0)


def stamp(c, motif, accent):
    ink = "#FFFAEC" if type_color(accent) == WHITE else "#090B0C"
    # All drawings fit into the 60 pt square above the tiny place name.
    rect(c, 0, 0, 78, 90, accent)
    for i in range(13):
        for y in (0, 90):
            circle(c, 3 + i * 6, y, 1.65, WHITE)
    for i in range(15):
        for x in (0, 78):
            circle(c, x, 3 + i * 6, 1.65, WHITE)
    for x in (5, 73):
        line(c, x, 5, x, 85, 0.7, ink)
    for y in (5, 85):
        line(c, 5, y, 73, y, 0.7, ink)
    label(c, "LOS ANGELES", 39, 78, "Bold", 7.4, ink, 1, "center", 62)
    c.setLineCap(1)
    if motif == "sailboat":
        circle(c, 56, 22, 5, ink)
        shape(c, ink, (38, 12), (38, 49), (16, 49))
        shape(c, ink, (41, 21), (41, 49), (58, 49))
        shape(c, ink, (13, 52), (64, 52), (55, 60), (23, 60))
        for x in (14, 28, 42, 56):
            shape(c, ink, (x, 64), (x + 3, 66, x + 9, 61, x + 12, 64), stroke=1.4)
    elif motif == "concha":
        circle(c, 39, 39, 25, ink)
        for dx in (-15, -4, 7, 18):
            shape(c, accent, (14 + dx, 12), (57 + dx, 26, 51 + dx, 46, 29 + dx, 65), stroke=2.3)
        shape(c, accent, (16, 60), (25, 35, 44, 19, 62, 26), stroke=2.3)
        shape(c, accent, (28, 68), (40, 43, 49, 36, 66, 39), stroke=2.3)
    elif motif == "swan":
        shape(
            c,
            ink,
            (11, 38),
            (20, 40, 27, 35, 36, 38),
            (47, 41, 48, 53, 53, 44),
            (59, 33, 41, 27, 47, 17),
            (51, 9, 62, 11, 63, 18),
            (68, 23),
            (57, 21),
            (49, 20, 60, 30, 61, 38),
            (67, 67, 19, 68, 11, 38),
        )
        circle(c, 58, 16.5, 1.7, accent)
        shape(c, accent, (21, 43), (26, 47, 33, 50, 42, 48), stroke=1.5)
        shape(c, accent, (26, 50), (29, 52, 36, 54, 40, 53), stroke=1.5)
        line(c, 15, 63, 62, 63, 1.6, ink)
    elif motif == "tower":
        line(c, 44, 31, 44, 11, 1.6, ink)
        shape(c, ink, (44, 11), (59, 15), (44, 20))
        shape(c, ink, (17, 29), (21, 24), (55, 24), (62, 29))
        shape(c, ink, (22, 31), (54, 31), (51, 45), (24, 45))
        for i in range(3):
            rect(c, 25 + 9 * i, 32, 7, 6, accent)
        line(c, 15, 47, 59, 47, 2.6, ink)
        line(c, 48, 48, 51, 64, 2.8, ink)
        line(c, 29, 48, 26, 64, 2.8, ink)
        line(c, 28, 48, 11, 64, 2.4, ink)
        for i in range(4):
            line(c, 48 + i, 51 + 4 * i, 62 + i, 51 + 4 * i, 1.3, ink)
        line(c, 55, 47, 62, 63, 1.5, ink)
        line(c, 10, 65, 67, 65, 1.5, ink)
    elif motif == "baseball":
        circle(c, 39, 39, 25, ink)
        for side in (-1, 1):

            def x(a, side=side):
                return 39 + side * a

            shape(c, accent, (x(17), 20), (x(6), 31, x(6), 47, x(17), 58), stroke=1.6)
            for dy in range(-15, 16, 5):
                d = 9 + 0.021 * dy**2
                line(c, x(d - 2.5), 39 + dy + 0.2 * dy, x(d + 2.5), 39 + dy - 0.2 * dy, 1.3, accent)
    elif motif == "dome":
        for x, y, r in [(39, 40, 14), (19, 48, 7.5), (59, 48, 7.5)]:
            circle(c, x, y, r, ink)
            rect(c, x - r, y, r * 2, 59 - y, ink)
            line(c, x - r, y + 1, x + r, y + 1, 1.4, accent)
        rect(c, 10, 59, 58, 2, ink)
        rect(c, 15, 63, 48, 1.5, ink)
        for x in (32, 39, 46):
            rect(c, x - 1.7, 46, 3.4, 13, accent)
        for x, y in [(18, 23), (52, 16), (62, 29)]:
            shape(
                c,
                ink,
                (x - 4, y),
                (x - 1, y - 1),
                (x, y - 5),
                (x + 1, y - 1),
                (x + 4, y),
                (x + 1, y + 1),
                (x, y + 5),
                (x - 1, y + 1),
            )
    elif motif == "wiltern":
        for i, h in enumerate([24, 34, 45, 52, 45, 34, 24]):
            x = 14.5 + 7 * i
            rect(c, x, 65 - h, 6, h, ink)
            rect(c, x + 2, 70 - h, 2, h - 11, accent)
        rect(c, 11, 45, 56, 11, accent)
        line(c, 11, 44, 67, 44, 1.4, ink)
        line(c, 11, 57, 67, 57, 1.4, ink)
        label(c, "WILTERN", 39, 54, "Bold", 9.5, ink, 0.9, "center", 55)
    elif motif == "plane":
        shape(
            c,
            ink,
            (18, 53),
            (13, 40),
            (17, 36),
            (25, 46),
            (36, 34),
            (22, 15),
            (26, 12),
            (45, 26),
            (55, 16),
            (60, 11, 67, 13, 62, 20),
            (52, 31),
            (65, 51),
            (61, 55),
            (43, 40),
            (31, 51),
            (41, 60),
            (37, 64),
            (24, 58),
            (17, 62),
            (14, 59),
        )


def postcard(c, palette, index):
    colors = palette.colors
    title, motif, tint, names = CARDS[index]
    rect(c, 0, 0, 600, 400, WHITE)
    c.saveState()
    c.translate(492, -26)
    stamp(c, motif, colors[tint])
    c.restoreState()
    # Postmark waves end just inside the perforated edge.
    for y in (44, 50, 56, 62):
        shape(
            c,
            "#76746D",
            (411, y),
            (433, y - 8, 452, y + 8, 472, y),
            (482, y - 4, 489, y - 3, 496, y - 2),
            stroke=0.85,
        )
    title_size = min(46, 437 / (width(title, "Display", 1, -0.01) + 0.04 * title.count(" ")))
    cursor = 28
    for word in title.split():
        label(c, word, cursor, 116, "Display", title_size, INK, -0.01 * title_size)
        cursor += width(word + " ", "Display", title_size, -0.01 * title_size) + 0.04 * title_size
    if cursor > 480:
        raise ValueError(f"Postcard title {title!r} overflowed to {cursor:.1f} pt (limit 480)")
    gap = 8
    w = (540 - 4 * gap) / 5
    for i, name in enumerate(names):
        x = 30 + i * (w + gap)
        rect(c, x, 144, w, 157, colors[name])
        fs, track = 14.2, -0.20
        lines = split_name(name, "Grotesk", fs, w, track)
        fs = min(fs, min((w - track * (len(t) - 1)) / width(t, "Grotesk", 1) for t in lines))
        for j, t in enumerate(lines):
            label(c, t, x, 326 + 17 * j, "Grotesk", fs, INK, track, limit=w)


def wall(c, palette):
    rect(c, 0, 0, W, H, "#ECE9E1")
    heading = [("Postcards ", "Roman", -2.7), ("from ", "Italic", -2.7), ("Los Angeles", "Roman", -2.7)]
    fs = 105
    cursor = (W - sum(width(t, f, fs, k) for t, f, k in heading)) / 2
    for t, f, k in heading:
        label(c, t, cursor, 175, f, fs, INK, k)
        cursor += width(t, f, fs, k)
    edge, gap = 75, 36
    w = (W - 2 * edge - gap) / 2
    h = w * 2 / 3
    top = H - edge - 4 * h - 3 * gap
    for i in range(len(CARDS)):
        x, y = edge + (i % 2) * (w + gap), top + (i // 2) * (h + gap)
        c.saveState()
        c.translate(x, H - y)
        c.scale(w / 600, w / 600)
        c.translate(0, -H)
        postcard(c, palette, i)
        c.restoreState()


def front(palette, index):
    def draw(c):
        c.translate(0, H)
        c.scale(0.72, 0.72)
        c.translate(0, -H)
        postcard(c, palette, index)

    return draw


POSTERS = [
    ("01-spectrum", "Los Angeles | 30 colors", field),
    ("02-light", "Los Angeles in Color", strips),
    ("03-css", "los-angeles.css | 75 colors", atlas),
    ("04-postcards", "Postcards from Los Angeles", wall),
]


def comparison(palette, *, out_dir=OUT):
    # Draw the four poster designs together for a quick wall-scale comparison.
    libs = _print_libs()
    Canvas, HexColor = libs["Canvas"], libs["HexColor"]
    border, gutter = 105, 90
    w, h = 2 * (W + border) + gutter, 2 * (H + border) + gutter
    content = BytesIO()
    c = Canvas(content, pagesize=(w, h), initialFontName="Grotesk")
    c.setFillColor(HexColor("#D3D1CC"))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    for i, (_, _, draw) in enumerate(POSTERS):
        c.saveState()
        c.translate(border + i % 2 * (W + gutter), border + (1 - i // 2) * (H + gutter))
        for delta, shade in [(18, "#CAC8C3"), (12, "#BFBDB8"), (6, "#B5B3AE")]:
            rect(c, delta * 0.45, delta, W, H, shade)
        draw(c, palette)
        c.restoreState()
    c.showPage()
    c.save()
    run(
        ["pdftocairo", "-singlefile", "-png", "-r", "34", "-", str(out_dir / "comparison")],
        input=content.getvalue(),
        check=True,
    )


def build_prints(palette, *, out_dir=OUT, studio_dir=STUDIO, include_300dpi=True):
    (out_dir / "pdf").mkdir(parents=True, exist_ok=True)
    (out_dir / "previews").mkdir(parents=True, exist_ok=True)
    if include_300dpi:
        (out_dir / "png-300dpi").mkdir(parents=True, exist_ok=True)
    _require_pdftocairo()
    register_fonts()

    resolutions = (72, 300) if include_300dpi else (72,)
    raster_jobs = []
    if include_300dpi:
        comparison(palette, out_dir=out_dir)

    all_posters = [
        *POSTERS,
        ("03-css-light", "los-angeles.css | 75 colors | Light", atlas_light),
        ("03-css-variables", "los-angeles.css | 75 CSS variables", atlas_variables),
    ]
    for stem, title, draw in all_posters:
        export(
            stem,
            title,
            [lambda c, draw=draw: draw(c, palette)],
            out_dir=out_dir,
            raster_jobs=raster_jobs,
            resolutions=resolutions,
        )
    export(
        "postcard-fronts-6x4",
        "Postcards from Los Angeles | 6 x 4",
        [front(palette, i) for i in range(len(CARDS))],
        out_dir=out_dir,
        size=(432, 288),
        resolutions=(),
    )
    build_web(palette, out_dir=out_dir, studio_dir=studio_dir)

    if raster_jobs:
        workers = min(len(raster_jobs), os.cpu_count() or 4)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda cmd: run(cmd, check=True), raster_jobs))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build hues.la website, CSS package, and print posters.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--web",
        action="store_true",
        help="rebuild website and npm package only (no ReportLab, fonts, or Poppler needed)",
    )
    mode.add_argument(
        "--previews",
        action="store_true",
        help="build PDFs, 72-DPI previews, and web files (skip 300-DPI PNGs and comparison)",
    )
    mode.add_argument(
        "--all",
        action="store_true",
        help="build everything including 300-DPI PNGs and wall comparison (default)",
    )
    parser.add_argument("--csv", type=Path, default=CSV_PATH, help="input palette CSV (default: studio/colors.csv)")
    parser.add_argument("--out", type=Path, default=OUT, help="output directory (default: output)")
    args = parser.parse_args(argv)

    palette = load_palette(args.csv)
    if args.web:
        build_web(palette, out_dir=args.out)
    else:
        build_prints(palette, out_dir=args.out, include_300dpi=not args.previews)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, RuntimeError, ValueError, KeyError) as exc:
        sys.exit(f"Error: {exc}")
