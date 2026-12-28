"""Postcard stamps, drawn once and rendered as PDF by print.py or SVG by web.py."""

if __package__:
    from .palette import DARK, WHITE, type_color
else:
    from palette import DARK, WHITE, type_color

CREAM = "#FFFAEC"


def stamp_ink(accent):
    return CREAM if type_color(accent) == WHITE else DARK


def stamp(pen, motif, accent):
    """Draw a 78 x 90 stamp. The pen supplies rect, circle, line, shape and label."""
    ink = stamp_ink(accent)
    # All drawings fit into the 60 pt square above the tiny place name.
    pen.rect(0, 0, 78, 90, accent)
    for i in range(13):
        for y in (0, 90):
            pen.circle(3 + i * 6, y, 1.65, WHITE)
    for i in range(15):
        for x in (0, 78):
            pen.circle(x, 3 + i * 6, 1.65, WHITE)
    for x in (5, 73):
        pen.line(x, 5, x, 85, 0.7, ink)
    for y in (5, 85):
        pen.line(5, y, 73, y, 0.7, ink)
    pen.label("LOS ANGELES", 39, 78.5, 8.4, ink, 0.45, 64)
    if motif == "battleship":
        pen.line(38, 10, 38, 22, 1.4, ink)
        pen.line(33, 14, 43, 14, 1.4, ink)
        pen.rect(34, 20, 8, 28, ink)
        pen.rect(28, 33, 19, 15, ink)
        pen.rect(22, 29, 5, 19, ink)
        for x in (31, 36.5, 42):
            pen.rect(x, 37, 2.6, 2.6, accent)
        # Two turrets forward and one aft, like the Iowa.
        for x, y, muzzle in ((49, 40, 64), (57, 45, 71), (12, 44, 7)):
            pen.rect(x, y, 8, 7, ink)
            pen.line(x + 4, y + 2, muzzle, y - 1, 1.6, ink)
        pen.shape(ink, (8, 50), (70, 50), (62, 60), (13, 60))
        for x in (14, 28, 42, 56):
            pen.shape(ink, (x, 65), (x + 3, 67, x + 9, 62, x + 12, 65), stroke=1.4)
    elif motif == "pass":
        pen.shape(ink, (10, 66), (10, 36), (19, 33, 27, 44, 33, 66))
        pen.shape(ink, (68, 66), (68, 30), (57, 28, 50, 42, 45, 66))
        # The freeway climbs to the gap between the hills.
        pen.shape(ink, (35.5, 66), (38.2, 45), (39.8, 45), (42.5, 66))
        for y, h in ((49, 3), (55, 4), (62, 4)):
            pen.rect(38.5, y, 1, h, accent)
        pen.shape(ink, (28, 20), (28, 15, 40, 14, 42, 20), (42, 25, 30, 26, 28, 20))
        pen.line(40, 19, 54, 17, 1.8, ink)
        pen.line(54, 13, 54, 20, 1.4, ink)
        pen.line(35, 16, 35, 12, 1.4, ink)
        pen.line(23, 11.5, 47, 11.5, 1.4, ink)
        pen.line(29, 28, 41, 28, 1.3, ink)
    elif motif == "swan":
        pen.shape(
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
        pen.circle(58, 16.5, 1.7, accent)
        pen.shape(accent, (21, 43), (26, 47, 33, 50, 42, 48), stroke=1.5)
        pen.shape(accent, (26, 50), (29, 52, 36, 54, 40, 53), stroke=1.5)
        pen.line(15, 63, 62, 63, 1.6, ink)
    elif motif == "tower":
        pen.line(44, 31, 44, 11, 1.6, ink)
        pen.shape(ink, (44, 11), (59, 15), (44, 20))
        pen.shape(ink, (17, 29), (21, 24), (55, 24), (62, 29))
        pen.shape(ink, (22, 31), (54, 31), (51, 45), (24, 45))
        for i in range(3):
            pen.rect(25 + 9 * i, 32, 7, 6, accent)
        pen.line(15, 47, 59, 47, 2.6, ink)
        pen.line(48, 48, 51, 64, 2.8, ink)
        pen.line(29, 48, 26, 64, 2.8, ink)
        pen.line(28, 48, 11, 64, 2.4, ink)
        for i in range(4):
            pen.line(48 + i, 51 + 4 * i, 62 + i, 51 + 4 * i, 1.3, ink)
        pen.line(55, 47, 62, 63, 1.5, ink)
        pen.line(10, 65, 67, 65, 1.5, ink)
    elif motif == "baseball":
        pen.circle(39, 39, 25, ink)
        for side in (-1, 1):

            def x(a, side=side):
                return 39 + side * a

            pen.shape(accent, (x(17), 20), (x(6), 31, x(6), 47, x(17), 58), stroke=1.6)
            for dy in range(-15, 16, 5):
                d = 9 + 0.021 * dy**2
                pen.line(x(d - 2.5), 39 + dy + 0.2 * dy, x(d + 2.5), 39 + dy - 0.2 * dy, 1.3, accent)
    elif motif == "funicular":
        # A stepped car on the Bunker Hill grade.
        pen.line(12, 66, 66, 39, 2.2, ink)
        for i in range(8):
            x = 15 + 6.4 * i
            pen.line(x, 64.5 - 3.2 * i, x + 2, 68.5 - 3.2 * i, 1.5, ink)
        pen.shape(ink, (18, 57.5), (18, 34), (58, 14), (58, 37.5))
        for i in range(4):
            x, y = 21.4 + 9.1 * i, 37 - 4.55 * i
            pen.shape(accent, (x, y), (x + 6, y - 3), (x + 6, y + 5.5), (x, y + 8.5))
        pen.line(20, 51.5, 56, 33.5, 1.2, accent)
        pen.line(15.5, 34.2, 60.5, 11.7, 2, ink)
    elif motif == "wiltern":
        for i, h in enumerate([24, 34, 45, 52, 45, 34, 24]):
            x = 14.5 + 7 * i
            pen.rect(x, 65 - h, 6, h, ink)
            pen.rect(x + 2, 70 - h, 2, h - 11, accent)
        pen.rect(11, 45, 56, 11, accent)
        pen.line(11, 44, 67, 44, 1.4, ink)
        pen.line(11, 57, 67, 57, 1.4, ink)
        pen.label("WILTERN", 39, 54, 9.5, ink, 0.9, 52)
    elif motif == "plane":
        pen.shape(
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


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


class SvgPen:
    def __init__(self):
        self.parts = []

    def rect(self, x, y, w, h, color):
        x, y, w, h = map(number, (x, y, w, h))
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def circle(self, x, y, r, color):
        self.parts.append(f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(r)}" fill="{color}"/>')

    def line(self, x, y, a, b, width, color):
        d = f"M{number(x)} {number(y)}L{number(a)} {number(b)}"
        self.parts.append(f'<path d="{d}" stroke="{color}" stroke-width="{number(width)}"/>')

    def shape(self, color, *points, stroke=0):
        commands = ["M" + " ".join(map(number, points[0]))]
        commands += [("L" if len(p) == 2 else "C") + " ".join(map(number, p)) for p in points[1:]]
        d = "".join(commands)
        if stroke:
            paint = f'fill="none" stroke="{color}" stroke-width="{number(stroke)}"'
        else:
            d, paint = d + "Z", f'fill="{color}"'
        self.parts.append(f'<path d="{d}" {paint}/>')

    def label(self, text, x, y, size, color, tracking, limit):
        # textLength holds the printed width when a device substitutes another sans serif.
        self.parts.append(
            f'<text x="{number(x)}" y="{number(y)}" font-size="{number(size)}" fill="{color}" '
            f'text-anchor="middle" textLength="{number(limit)}">{text}</text>'
        )


def stamp_svg(motif, accent):
    pen = SvgPen()
    stamp(pen, motif, accent)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" class="stamp" aria-hidden="true" viewBox="0 0 78 90" '
        'stroke-linecap="round" font-family="Helvetica Neue,Helvetica,Arial,sans-serif" font-weight="700">'
        + "".join(pen.parts)
        + "</svg>"
    )
