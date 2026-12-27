"""Build the hues.la website and los-angeles.css package using Python stdlib only."""

import csv
import io
import json
import re
import shutil
import sys
from pathlib import Path

if __package__:
    from .palette import CSV_PATH, load_palette
    from .sunset import BANDS, pixel_sunset
else:
    from palette import CSV_PATH, load_palette
    from sunset import BANDS, pixel_sunset

ROOT = Path(__file__).resolve().parents[1]
STUDIO = Path(__file__).resolve().parent
OUT = ROOT / "output"

# Postcards use a 600 x 400 drawing scaled to either the wall sheet or 6 x 4 inches.
BRAKES = "405 Brake Lights"
CARDS = [
    (
        "Sunday in San Pedro",
        "sailboat",
        "Port of LA",
        ["Marine Layer", "Port of LA", "San Pedro", "Guava Paleta", "Golden Hour"],
    ),
    (
        "A pink box of conchas",
        "concha",
        "Valley Crape Myrtle",
        ["June Gloom", "Union Station", "Olvera Street", "Pink Conchas", "Little Ethiopia Coffee"],
    ),
    (
        "Swan boats for two",
        "swan",
        "Echo Park Lake",
        ["Echo Park Lake", "Mexican Fan Palm", "Jacaranda", "Downtown Skyline", "Sodium Lights"],
    ),
    (
        "Just one more wave",
        "tower",
        "Angels Flight",
        ["PCH", "Salt Air", "Lifeguard Towers", "Venice Beach", "Golden Hour"],
    ),
    (
        "Nine innings in July",
        "baseball",
        "Dodger Stadium",
        ["Elysian Park", "Dodger Stadium", "Golden Hour", "Downtown Skyline", "Bacon Dogs"],
    ),
    (
        "The view from Griffith",
        "dome",
        "Griffith Park",
        ["Griffith Park", "Griffith Observatory", "LAPD Helicopter", "101 Headlights", "Coyote Eyes"],
    ),
    (
        "After the encore",
        "wiltern",
        "Koreatown",
        ["Koreatown", "Lakers Purple", "Metro K Line", "Taco Truck", "Trompo al Pastor"],
    ),
    (
        "“I’m five minutes away”",
        "plane",
        "405 Brake Lights",
        ["The 405", BRAKES, BRAKES, BRAKES, "LAX Pylons"],
    ),
]


def render_variables(template, variables):
    """Resolve {{color name}} references in the site and package guide."""
    return re.sub(r"\{\{([^{}]+)\}\}", lambda match: variables[match[1]], template)


def stylesheet(palette):
    lines = [":root {"]
    used = set()
    for group, names in palette.groups.items():
        if len(lines) > 1:
            lines.append("")
        lines.append(f"  /* {group} */")
        for name in names:
            key = palette.variables[name]
            if key in used:
                raise ValueError(f"Duplicate CSS property {key}")
            used.add(key)
            lines.append(f"  {key}: {palette.colors[name]};")
    return "\n".join(lines) + "\n}\n"


def csv_export(palette):
    buf = io.StringIO()
    fieldnames = list(palette.rows[0].keys())
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(palette.rows)
    return buf.getvalue()


def validate_card_references(palette):
    missing = {
        name
        for _, _, stamp, names in CARDS
        for name in (stamp, *names)
        if name not in palette.colors
    }
    if missing:
        raise KeyError(f"Unknown color(s) referenced in CARDS: {', '.join(sorted(missing))}")


def build_web(palette=None, *, out_dir=OUT, studio_dir=STUDIO, csv_path=CSV_PATH):
    """Build output/site/ and output/package/ without PDF or font dependencies."""
    if palette is None:
        palette = load_palette(csv_path)
    validate_card_references(palette)

    css_text = stylesheet(palette)
    site, package = out_dir / "site", out_dir / "package"
    for folder in (site, package):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "los-angeles.css").write_text(css_text, encoding="utf-8")
    (site / "los-angeles.csv").write_text(csv_export(palette), encoding="utf-8")

    entries = [
        {"name": r["name"], "variable": r["variable"], "hex": r["hex"], "group": r["palette"]}
        for r in palette.rows
    ]
    (package / "colors.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    source = studio_dir / "package"
    shutil.copyfile(source / "package.json", package / "package.json")
    readme = render_variables((source / "README.md").read_text(encoding="utf-8"), palette.variables)
    (package / "README.md").write_text(readme, encoding="utf-8")

    cards = [{"title": title, "names": names} for title, _, _, names in CARDS]
    full_names = {r["name"]: r["full_name"] for r in palette.rows if r.get("full_name")}
    payload = {"colors": entries, "cards": cards, "fullNames": full_names}
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    template = render_variables((studio_dir / "site.html").read_text(encoding="utf-8"), palette.variables)
    html = template.replace("__PALETTE_DATA__", data).replace("__PALETTE_CSS__", css_text)
    sunset = pixel_sunset([palette.colors[name] for name in BANDS])
    (site / "index.html").write_text(html.replace("__PIXEL_SUNSET__", sunset), encoding="utf-8")
    (site / "pixel-sunset.svg").write_text(sunset + "\n", encoding="utf-8")

    poster_pdf = out_dir / "pdf" / "03-css-variables.pdf"
    if poster_pdf.exists():
        shutil.copyfile(poster_pdf, site / "los-angeles.pdf")
    else:
        print(
            f"Note: {poster_pdf} not found; skipped copying los-angeles.pdf (run studio/print.py to generate prints).",
            file=sys.stderr,
        )


if __name__ == "__main__":
    build_web()
