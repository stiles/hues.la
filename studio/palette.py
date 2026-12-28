"""Read the palette in display order without deriving tokens from display names."""

import csv
import re
from dataclasses import dataclass
from pathlib import Path

CSV_PATH = Path(__file__).with_name("colors.csv")


WHITE, DARK = "#FFFFFF", "#090B0C"


@dataclass(frozen=True)
class Palette:
    rows: list[dict[str, str]]
    groups: dict[str, list[str]]
    colors: dict[str, str]
    variables: dict[str, str]


def luminance(color):
    """WCAG relative luminance of a six-digit hex color."""
    values = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    light = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]
    return sum(v * w for v, w in zip(light, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    a, b = sorted((luminance(a), luminance(b)))
    return (b + 0.05) / (a + 0.05)


def is_pale(color):
    """Colors that need an outline on white or warm paper. site/home.js uses the same cutoff."""
    return luminance(color) > 0.65


def type_color(background):
    return WHITE if luminance(background) < 0.185 else DARK


def read_colors(path=CSV_PATH):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = ("palette", "name", "variable", "hex")
        if not reader.fieldnames or not set(fields) <= set(reader.fieldnames):
            raise ValueError(f"{path}: expected columns {', '.join(fields)}")
        rows = list(reader)

    seen = {field: set() for field in ("name", "variable", "hex")}
    for line, row in enumerate(rows, 2):
        if None in row:
            raise ValueError(f"{path}:{line}: unexpected extra column(s)")
        for field in fields:
            value = row[field]
            if not value or value.strip() != value:
                raise ValueError(f"{path}:{line}: missing or untrimmed {field}")
        full_name = row.get("full_name")
        if full_name and full_name.strip() != full_name:
            raise ValueError(f"{path}:{line}: untrimmed full_name")
        if not re.fullmatch(r"--[a-z0-9]+(?:-[a-z0-9]+)*", row["variable"]):
            raise ValueError(f"{path}:{line}: invalid CSS variable {row['variable']!r}")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", row["hex"]):
            raise ValueError(f"{path}:{line}: invalid hex {row['hex']!r}")
        for field, values in seen.items():
            key = row[field].casefold()
            if key in values:
                raise ValueError(f"{path}:{line}: duplicate {field} {row[field]!r}")
            values.add(key)
    return rows


def display_groups(rows):
    """One contiguous block per collection, in the order it occurs in the CSV."""
    groups = {}
    previous = None
    for row in rows:
        group = row["palette"]
        if group != previous:
            if group in groups:
                raise ValueError(f"Keep all {group} rows together in colors.csv")
            groups[group] = []
            previous = group
        groups[group].append(row["name"])
    if set(groups) != {"Daytime", "Golden Hour", "After Dark"} or any(len(g) != 25 for g in groups.values()):
        raise ValueError("Expected 25 colors each in Daytime, Golden Hour and After Dark")
    return groups


def load_palette(path=CSV_PATH):
    rows = read_colors(path)
    return Palette(
        rows=rows,
        groups=display_groups(rows),
        colors={row["name"]: row["hex"] for row in rows},
        variables={row["name"]: row["variable"] for row in rows},
    )
