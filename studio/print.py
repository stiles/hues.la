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
from itertools import groupby
from math import cos, pi, sin
from pathlib import Path
from subprocess import run
from typing import NamedTuple

if __package__:
    from .palette import CSV_PATH, WHITE, is_pale, load_palette, type_color
    from .stamps import stamp
    from .sunset import BANDS, sunset_grid
    from .web import CARDS, COLLECTIONS, OUT, STATIC, STUDIO, build_web, update_static
else:
    from palette import CSV_PATH, WHITE, is_pale, load_palette, type_color
    from stamps import stamp
    from sunset import BANDS, sunset_grid
    from web import CARDS, COLLECTIONS, OUT, STATIC, STUDIO, build_web, update_static

W, H = 20 * 72, 30 * 72
INK = "#191C1B"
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


def swatch(c, x, y, w, h, color):
    """A color block. Pale ones get a hairline so their edges hold on light paper."""
    rect(c, x, y, w, h, color)
    if is_pale(color):
        c.setStrokeColor(_print_libs()["HexColor"]("#B9BBBA"))
        c.setLineWidth(0.6)
        c.rect(x + 0.3, H - y - h + 0.3, w - 0.6, h - 0.6, stroke=1, fill=0)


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
                "California Poppies",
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
        "Bradbury Building",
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
    label(c, "hues.la", W - edge, 128, "MonoMedium", 20, fg, align="right")
    label(c, "75 colors", W - edge, 156, "Mono", 20, muted, align="right")
    for idx, (group, names) in enumerate(palette.groups.items()):
        y0 = 263 + 635 * idx
        label(c, group, edge, y0, "Grotesk", 32, fg, -0.8)
        line(c, edge + width(group, "Grotesk", 32, -0.8) + 20, y0 - 10, W - edge, y0 - 10, 0.95, rule)
        for n, name in enumerate(names):
            x, y = edge + n % 5 * (w + gap), y0 + 22 + n // 5 * 111
            swatch(c, x, y, w, 67, colors[name])
            text = palette.variables[name] if variables else name
            font = "MonoMedium" if variables else "Grotesk"
            fs = min(14.6 if variables else 16.5, (w - 71 + 0.23 * (len(text) - 1)) / width(text, font, 1))
            label(c, text, x, y + 89, font, fs, fg, -0.23, limit=w - 71)
            label(c, colors[name], x + w, y + 89, "Mono", 13.4, muted, align="right")


def atlas_light(c, palette):
    atlas(c, palette, light=True)


def atlas_variables(c, palette):
    atlas(c, palette, light=True, variables=True)


def export(stem, title, pages, *, out_dir=OUT, size=(W, H), folder="pdf"):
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

    target = out_dir / folder / (stem + ".pdf")
    result.write(target)
    return target


def raster_command(pdf, target, *, dpi=None, pixels=None, transparent=False):
    """Render page one at a resolution or an exact pixel width."""
    scale = ["-r", str(dpi)] if dpi else ["-scale-to-x", str(pixels), "-scale-to-y", "-1"]
    if transparent:
        scale.append("-transp")
    return ["pdftocairo", "-singlefile", "-png", *scale, str(pdf), str(target)]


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


class PrintPen:
    """Let stamps.py draw on a ReportLab canvas."""

    def __init__(self, c):
        self.c = c
        c.setLineCap(1)

    def rect(self, *args):
        rect(self.c, *args)

    def circle(self, *args):
        circle(self.c, *args)

    def line(self, *args):
        line(self.c, *args)

    def shape(self, *args, **kwargs):
        shape(self.c, *args, **kwargs)

    def label(self, text, x, y, size, color, tracking, limit):
        label(self.c, text, x, y, "Bold", size, color, tracking, "center", limit)


def postcard(c, palette, index):
    colors = palette.colors
    card = CARDS[index]
    title, names = card.title, card.names
    rect(c, 0, 0, 600, 400, WHITE)
    c.saveState()
    c.translate(492, -26)
    stamp(PrintPen(c), card.motif, colors[card.stamp])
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
        swatch(c, x, 144, w, 157, colors[name])
        fs, track = 14.2, -0.20
        lines = split_name(name, "Grotesk", fs, w, track)
        fs = min(fs, min((w - track * (len(t) - 1)) / width(t, "Grotesk", 1) for t in lines))
        for j, t in enumerate(lines):
            label(c, t, x, 326 + 17 * j, "Grotesk", fs, INK, track, limit=w)
    label(c, "hues.la", 570, 381, "Grotesk", 10, "#5F6260", align="right")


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


def collection_print(group):
    """An 8 x 10 of one collection: 25 colors, like the original family print."""

    def draw(c, palette):
        w, h, edge, gap = 576, 720, 48, 10
        rect(c, 0, 0, w, h, PAPER)
        label(c, "Los Angeles", edge - 1, 98, "Display", 58, INK, -1)
        label(c, group, w - edge, 85, "MonoMedium", 9.5, INK, align="right")
        label(c, "25 colors", w - edge, 98, "Mono", 8.5, "#525961", align="right")
        line(c, edge, 121, w - edge, 121, 1.1, INK)
        cell = (w - 2 * edge - 4 * gap) / 5
        for i, name in enumerate(palette.groups[group]):
            x, y = edge + i % 5 * (cell + gap), 139 + i // 5 * 105
            swatch(c, x, y, cell, 76, palette.colors[name])
            size = min(8.2, cell / width(name, "Grotesk", 1))
            label(c, name, x, y + 87, "Grotesk", size, INK, limit=cell)
            label(c, palette.colors[name], x, y + 96.5, "Mono", 6.6, "#525961")
        label(c, "hues.la", w - edge, 689, "Grotesk", 8, "#525961", align="right")

    return draw


def social_home(c, palette):
    w, h = SOCIAL
    rect(c, 0, 0, w, h, PAPER)
    size, track = 300, -12
    label(c, "hues", 52, 300, "Bold", size, INK, track)
    label(c, ".la", 52 + width("hues", "Bold", size, track) + track, 300, "Bold", size, palette.colors["Angels Flight"], track)
    label(c, "A field guide to Los Angeles in 75 colors", 68, 404, "Grotesk", 48, INK, -1)
    for i, color in enumerate(palette.colors.values()):
        rect(c, i * w / 75, 490, w / 75 + 0.2, h - 490, color)


def social_card(card):
    def draw(c, palette):
        w, h = SOCIAL
        rect(c, 0, 0, w, h, WHITE)
        c.saveState()
        c.translate(944, H - 52)
        c.scale(2.5, 2.5)
        c.translate(0, -H)
        stamp(PrintPen(c), card.motif, palette.colors[card.stamp])
        c.restoreState()
        lines = split_name(card.title, "Display", 104, 780, -1)
        for i, text in enumerate(lines):
            label(c, text, 58, 250 - 100 * (len(lines) - 1 - i), "Display", 104, INK, -1, limit=840)
        gap = 14
        cell = (w - 120 - 4 * gap) / 5
        for i, name in enumerate(card.names):
            swatch(c, 60 + i * (cell + gap), 320, cell, 206, palette.colors[name])
        label(c, "hues.la", 60, 585, "Bold", 30, INK, -0.8)
        label(c, "A palette from Los Angeles", w - 60, 585, "Grotesk", 24, "#525961", align="right")

    return draw


SOCIAL = (1200, 630)

POSTERS = [
    ("01-spectrum", "Los Angeles | 30 colors", field),
    ("02-light", "Los Angeles in Color", strips),
    ("03-css", "los-angeles.css | 75 colors", atlas),
    ("04-postcards", "Postcards from Los Angeles", wall),
]


class Sticker(NamedTuple):
    """A die-cut sunset sticker, measured in sunset pixels. The art is 64 wide and 35 tall."""

    type_size: float
    baseline: float
    halo: float
    base: float  # Where the white shape ends, before the border is added.

    @property
    def size(self):
        return STICKER_WIDTH, (self.base - 3 + 2 * STICKER_BORDER) * STICKER_PIXEL


STICKER_WIDTH = 4 * 72
# Wide enough to keep the tall palm, which leans past the sun, off the cut line.
STICKER_BORDER = 4.8
STICKER_PIXEL = STICKER_WIDTH / (64 + 2 * STICKER_BORDER)
STICKERS = {
    "hues-la-sticker": Sticker(type_size=16.5, baseline=38, halo=1.25, base=38),
    # Small type in the border, so the whole sunset shows.
    "hues-la-sticker-small-logo": Sticker(type_size=6.6, baseline=41.4, halo=0, base=39.6),
}


def sticker(spec):
    def draw(c, palette):
        sky = [palette.colors[name] for name in BANDS]
        white = _print_libs()["HexColor"](WHITE)
        size, track = spec.type_size, -0.042 * spec.type_size
        c.translate(0, H)
        c.scale(STICKER_PIXEL, STICKER_PIXEL)
        c.translate(STICKER_BORDER, 3 - H - STICKER_BORDER)
        c.setLineJoin(1)
        c.setLineCap(1)

        # The white die-cut shape: the sun, squared off at the base, grown by the border.
        c.setStrokeColor(white)
        c.setFillColor(white)
        c.setLineWidth(2 * STICKER_BORDER)
        back = c.beginPath()
        back.moveTo(64, H - spec.base)
        back.lineTo(64, H - 35)
        back.arcTo(0, H - 67, 64, H - 3, 0, 180)
        back.lineTo(0, H - spec.base)
        back.close()
        c.drawPath(back, stroke=1, fill=1)

        grid = sunset_grid()
        for y, row in enumerate(grid):
            u = 0
            for band, cells in groupby(row):
                w = len(list(cells))
                if band is not None:
                    # Overlap the pixels to the right and below so no hairlines show between them.
                    right = 0.04 if u + w < 64 and row[u + w] is not None else 0
                    below = 0.04 if y < 34 and None not in grid[y + 1][u : u + w] else 0
                    rect(c, u, y, w + right, 1 + below, sky[band])
                u += w

        length = width("hues.la", "Bold", size, track)
        x = 32 - length / 2
        if spec.halo:
            # The strip clears stray pixels from inside the letters.
            c.setStrokeColor(white)
            c.setFillColor(white)
            c.setLineWidth(2 * spec.halo)
            c.setFont("Bold", size)
            c.drawString(x, H - spec.baseline, "hues.la", charSpace=track, mode=2)
            inset = 0.06 * size
            rect(c, x + inset, spec.baseline - 0.5 * size, length - 2 * inset, 0.5 * size, WHITE)
        label(c, "hues", x, spec.baseline, "Bold", size, INK, track)
        x += width("hues", "Bold", size, track) + track
        label(c, ".la", x, spec.baseline, "Bold", size, palette.colors["Angels Flight"], track)

    return draw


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


def build_prints(palette, *, out_dir=OUT, studio_dir=STUDIO, include_300dpi=True, static_dir=None):
    folders = ["pdf", "previews", "images", "social"] + (["png-300dpi"] if include_300dpi else [])
    for folder in folders:
        (out_dir / folder).mkdir(parents=True, exist_ok=True)
    _require_pdftocairo()
    register_fonts()

    jobs = []
    if include_300dpi:
        comparison(palette, out_dir=out_dir)

    def page(draw):
        return lambda c: draw(c, palette)

    prints = [
        *((stem, title, draw, (W, H)) for stem, title, draw in POSTERS),
        ("03-css-light", "los-angeles.css | 75 colors | Light", atlas_light, (W, H)),
        ("03-css-variables", "los-angeles.css | 75 CSS variables", atlas_variables, (W, H)),
        *(
            (slug, f"Los Angeles | {group} | 8 x 10", collection_print(group), (576, 720))
            for group, slug in COLLECTIONS.items()
        ),
    ]
    for stem, title, draw, size in prints:
        pdf = export(stem, title, [page(draw)], out_dir=out_dir, size=size)
        jobs.append(raster_command(pdf, out_dir / "previews" / stem, dpi=72))
        if include_300dpi:
            jobs.append(raster_command(pdf, out_dir / "png-300dpi" / stem, dpi=300))
        if stem in {"03-css-variables", "04-postcards", *COLLECTIONS.values()}:
            jobs.append(raster_command(pdf, out_dir / "images" / stem, pixels=900))
    fronts = export(
        "postcard-fronts-6x4",
        "Postcards from Los Angeles | 6 x 4",
        [front(palette, i) for i in range(len(CARDS))],
        out_dir=out_dir,
        size=(432, 288),
    )
    jobs.append(raster_command(fronts, out_dir / "images/postcard-fronts-6x4", pixels=900))

    for stem, spec in STICKERS.items():
        pdf = export(stem, "hues.la sunset sticker", [page(sticker(spec))], out_dir=out_dir, size=spec.size)
        jobs.append(raster_command(pdf, out_dir / "pdf" / stem, dpi=600, transparent=True))
        jobs.append(raster_command(pdf, out_dir / "images" / stem, pixels=900, transparent=True))

    social = [("social-home", "hues.la", social_home)]
    social += [(f"social-{card.slug}", card.title, social_card(card)) for card in CARDS]
    for stem, title, draw in social:
        pdf = export(stem, title, [page(draw)], out_dir=out_dir, size=SOCIAL, folder="social")
        jobs.append(raster_command(pdf, out_dir / "images" / stem, pixels=SOCIAL[0]))

    with ThreadPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 4)) as pool:
        list(pool.map(lambda cmd: run(cmd, check=True), jobs))
    # The website copies the finished PDFs and images. Trial builds leave the committed ones alone.
    static_dir = static_dir or out_dir / "static"
    update_static(palette, out_dir, static_dir)
    build_web(palette, out_dir=out_dir, studio_dir=studio_dir, static_dir=static_dir)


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
        real = args.out.resolve() == OUT and args.csv.resolve() == CSV_PATH
        build_prints(
            palette,
            out_dir=args.out,
            include_300dpi=not args.previews,
            static_dir=STATIC if real else None,
        )


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, RuntimeError, ValueError, KeyError) as exc:
        sys.exit(f"Error: {exc}")
