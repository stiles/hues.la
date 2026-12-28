"""Draw the pixel sunset for the main site from nine colors in the palette."""

from itertools import groupby

BANDS = (
    "Golden Hour", "California Poppies", "Angels Flight", "Guava Paleta",
    "Valley Crape Myrtle", "Sunset Boulevard", "San Gabriels",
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
    if len(sky) != len(BANDS):
        raise ValueError(f"Expected {len(BANDS)} sky colors, got {len(sky)}")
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
