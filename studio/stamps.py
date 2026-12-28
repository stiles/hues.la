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
    if motif == "sailboat":
        pen.circle(56, 22, 5, ink)
        pen.shape(ink, (38, 12), (38, 49), (16, 49))
        pen.shape(ink, (41, 21), (41, 49), (58, 49))
        pen.shape(ink, (13, 52), (64, 52), (55, 60), (23, 60))
        for x in (14, 28, 42, 56):
            pen.shape(ink, (x, 64), (x + 3, 66, x + 9, 61, x + 12, 64), stroke=1.4)
    elif motif == "concha":
        pen.circle(39, 39, 25, ink)
        pen.shape(accent, (15.2, 18.7), (39.8, 32, 32.7, 48.9, 14, 65), stroke=2.3)
        for dx in (-4, 7, 18):
            pen.shape(accent, (14 + dx, 12), (57 + dx, 26, 51 + dx, 46, 29 + dx, 65), stroke=2.3)
        pen.shape(accent, (16, 60), (25, 35, 44, 19, 62, 26), stroke=2.3)
        pen.shape(accent, (28, 68), (40, 43, 49, 36, 66, 39), stroke=2.3)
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
    elif motif == "dome":
        for x, y, r in [(39, 40, 14), (19, 48, 7.5), (59, 48, 7.5)]:
            pen.circle(x, y, r, ink)
            pen.rect(x - r, y, r * 2, 59 - y, ink)
            pen.line(x - r, y + 1, x + r, y + 1, 1.4, accent)
        pen.rect(10, 59, 58, 2, ink)
        pen.rect(15, 63, 48, 1.5, ink)
        for x in (32, 39, 46):
            pen.rect(x - 1.7, 46, 3.4, 13, accent)
        for x, y in [(18, 23), (52, 16), (62, 29)]:
            pen.shape(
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
