"""Build the hues.la website and los-angeles.css package using Python stdlib only."""

import csv
import io
import json
import re
import shutil
import sys
from html import escape
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .icons import favicon_ico, favicon_svg, touch_icon
    from .palette import CSV_PATH, contrast, is_pale, load_palette
    from .stamps import stamp_svg
    from .sunset import BANDS, pixel_sunset
else:
    from icons import favicon_ico, favicon_svg, touch_icon
    from palette import CSV_PATH, contrast, is_pale, load_palette
    from stamps import stamp_svg
    from sunset import BANDS, pixel_sunset

ROOT = Path(__file__).resolve().parents[1]
STUDIO = Path(__file__).resolve().parent
OUT = ROOT / "output"

SITE_URL = "https://hues.la/"


class Card(NamedTuple):
    slug: str  # Part of a public link. Don't change it after launch.
    title: str
    motif: str
    stamp: str
    names: list[str]
    note: str


# Printed postcards use a 600 x 400 drawing scaled to either the wall sheet or 6 x 4 inches.
BRAKES = "405 Brake Lights"
CARDS = [
    Card(
        "sunday-in-san-pedro",
        "Sunday in San Pedro",
        "sailboat",
        "Port of LA",
        ["Marine Layer", "Port of LA", "San Pedro", "Guava Paleta", "Golden Hour"],
        "The fog lifted around noon. We ate paletas by the water and watched a container ship take an hour to leave.",
    ),
    Card(
        "a-pink-box-of-conchas",
        "A pink box of conchas",
        "concha",
        "Valley Crape Myrtle",
        ["June Gloom", "Union Station", "Olvera Street", "Pink Conchas", "Little Ethiopia Coffee"],
        "I only went in for coffee. There were a dozen when I left the bakery.",
    ),
    Card(
        "swan-boats-for-two",
        "Swan boats for two",
        "swan",
        "Echo Park Lake",
        ["Echo Park Lake", "Mexican Fan Palm", "Jacaranda", "Downtown Skyline", "Sodium Lights"],
        "You pedaled, I steered. We went in a circle twice and called it a tour.",
    ),
    Card(
        "just-one-more-wave",
        "Just one more wave",
        "tower",
        "Angels Flight",
        ["PCH", "Salt Air", "Lifeguard Towers", "Venice Beach", "Golden Hour"],
        "That was the last one. OK, that was the last one. Start dinner without me.",
    ),
    Card(
        "nine-innings-in-july",
        "Nine innings in July",
        "baseball",
        "Dodger Stadium",
        ["Elysian Park", "Dodger Stadium", "Golden Hour", "Downtown Skyline", "Bacon Dogs"],
        "Half our row left in the seventh to beat the traffic. They heard the home run from the parking lot.",
    ),
    Card(
        "the-view-from-griffith",
        "The view from Griffith",
        "dome",
        "Griffith Park",
        ["Griffith Park", "Griffith Observatory", "LAPD Helicopter", "101 Headlights", "Coyote Eyes"],
        "We could see all the way to the ocean. We could not see where we parked.",
    ),
    Card(
        "after-the-encore",
        "After the encore",
        "wiltern",
        "Koreatown",
        ["Koreatown", "Lakers Purple", "Metro K Line", "Taco Truck", "Trompo al Pastor"],
        "My ears are still ringing. Two al pastor, please. Sorry, was I shouting?",
    ),
    Card(
        "im-five-minutes-away",
        "“I’m five minutes away”",
        "plane",
        "405 Brake Lights",
        ["The 405", BRAKES, BRAKES, BRAKES, "LAX Pylons"],
        "I’m just getting on the 405.",
    ),
]

# Each collection's 8 x 10 print.
COLLECTIONS = {
    "Daytime": "daytime-8x10",
    "Golden Hour": "golden-hour-8x10",
    "After Dark": "after-dark-8x10",
}

# Built by print.py: title, note, PDF in output/pdf/, its path on the site, preview, preview height at 900 px wide.
PRINTS = [
    (
        "All 75 colors",
        "20 × 30 inches, with CSS variables and hex codes. It also scales to 24 × 36, 16 × 24 or 12 × 18.",
        "03-css-variables.pdf",
        "los-angeles.pdf",
        "03-css-variables.png",
        1350,
    ),
    *(
        (group, "8 × 10 inches, with 25 colors. Fits a standard frame.", f"{slug}.pdf", f"prints/{slug}.pdf", f"{slug}.png", 1125)
        for group, slug in COLLECTIONS.items()
    ),
    (
        "Postcard poster",
        "20 × 30 inches, with all eight postcards on one sheet.",
        "04-postcards.pdf",
        "prints/postcards-20x30.pdf",
        "04-postcards.png",
        1350,
    ),
    (
        "Eight postcards",
        "6 × 4 inches each, one to a page. Print on card stock, write on the back and mail them.",
        "postcard-fronts-6x4.pdf",
        "prints/postcards-6x4.pdf",
        "postcard-fronts-6x4.png",
        600,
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
        for card in CARDS
        for name in (card.stamp, *card.names)
        if name not in palette.colors
    }
    if missing:
        raise KeyError(f"Unknown color(s) referenced in CARDS: {', '.join(sorted(missing))}")


def postcard_css(card, palette):
    """The card's colors plus a striped background."""
    keys = [palette.variables[name] for name in card.names]
    colors = [f"{palette.variables[name]}: {palette.colors[name]};" for name in dict.fromkeys(card.names)]
    # The drive to LAX needs all three red lights, even though they share a variable.
    stops = ",\n    ".join(f"var({key}) {i * 20}% {(i + 1) * 20}%" for i, key in enumerate(keys))
    colors.append(f"--postcard: linear-gradient(to right,\n    {stops}\n  );")
    return ":root {\n  " + "\n  ".join(colors) + "\n}"


class Site:
    """Fill the templates in studio/site/ and write pages to output/site/."""

    def __init__(self, palette, folder, templates):
        self.palette, self.folder, self.templates = palette, folder, templates
        self.sunset = pixel_sunset([palette.colors[name] for name in BANDS])
        self.shared = {
            "PALETTE_CSS": stylesheet(palette),
            "PIXEL_SUNSET": self.sunset,
            "READABLE": str(sum(contrast(c, "#faf8f3") >= 4.5 for c in palette.colors.values())),
        }

    def template(self, name, **values):
        """Resolve {{color name}} and __KEY__ in one template. Inserted values are left alone."""
        text = render_variables((self.templates / name).read_text(encoding="utf-8"), self.palette.variables)
        values = self.shared | values
        return re.sub(r"__([A-Z]+(?:_[A-Z]+)*)__", lambda match: values[match[1]], text)

    def page(self, path, title, description, main, *, image="home", image_alt=None, scripts=(), tools="", noindex=False):
        """Write one page. path is "" for the homepage and ends in "/" or ".html" otherwise."""
        # The host serves 404.html at any depth, so its links start at the domain root.
        root = "/" if noindex else "../" * path.count("/")
        home = path == ""
        masthead = path in ("about/", "prints/")
        nav = []
        for label, href, view in (
            ("All colors", "#colors", "colors"),
            ("Postcards", "#postcards", "postcards"),
            ("Prints", "prints/", None),
            ("About", "about/", None),
        ):
            attrs = f' data-view="{view}"' if home and view else ""
            if path == href:
                attrs += ' aria-current="page"'
            nav.append(f'<a href="{root}{href}"{attrs}>{label}</a>')
        indexing = (
            '<meta name="robots" content="noindex">'
            if noindex
            else f'<link rel="canonical" href="{SITE_URL}{path}">\n<meta property="og:url" content="{SITE_URL}{path}">'
        )
        html = self.template(
            "layout.html",
            ROOT=root,
            TITLE=escape(title),
            DESCRIPTION=escape(description),
            INDEXING=indexing,
            IMAGE=f"{SITE_URL}images/social-{image}.png",
            IMAGE_ALT=escape(image_alt or "hues.la, a field guide to Los Angeles in 75 colors"),
            SITE_CSS=self.template("site.css"),
            HEADER=self.template(
                "home-header.html" if home else "masthead.html" if masthead else "page-header.html",
                ROOT=root,
            ),
            NAV="\n    ".join(nav),
            TOOLS=tools,
            MAIN=main,
            AFTER=self.template("dialog.html", ROOT=root),
            SCRIPT="".join(scripts if home else (*scripts, self.template("usage.js"))),
        )
        target = self.folder / (path if path.endswith(".html") else path + "index.html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")


def prints_page():
    items = []
    for i, (title, note, _, href, image, height) in enumerate(PRINTS):
        name = href.rsplit("/", 1)[-1]
        lazy = "" if i < 3 else ' loading="lazy"'
        items.append(
            f'''  <section class="print">
    <img src="../images/{image}" width="900" height="{height}" alt="Preview of the {escape(title)} print"{lazy}>
    <h2>{escape(title)}</h2>
    <p>{escape(note)}</p>
    <a class="get" href="../{href}" download="{name}" aria-label="Download PDF: {escape(title)}">Download PDF</a>
  </section>
'''
        )
    return (
        '<h1 class="page-title">Prints</h1>\n'
        '<p class="page-lede">Free PDFs to print at home or at a print shop. '
        '<a href="../about/#reuse">Read about reuse</a>.</p>\n'
        f'<div class="prints">\n{"".join(items)}</div>\n'
    )


def postcard_page(index, palette):
    card = CARDS[index]
    icon = (
        '<svg width="{0}" height="{0}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{1}</svg>'
    )
    copy_path = (
        '<rect x="7" y="7" width="11" height="11" rx="1.6"/><path d="M13 6V3.6A1.6 1.6 0 0 0 11.4 2H3.6A1.6 1.6 0 0 0 '
        '2 3.6v7.8A1.6 1.6 0 0 0 3.6 13H6"/>'
    )
    link_path = (
        '<path d="M8.5 11.5a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1M11.5 8.5a3.5 3.5 0 0 0-5 0l-3 3a3.5 '
        '3.5 0 0 0 5 5l1-1"/>'
    )
    chips = []
    for name in card.names:
        color = palette.colors[name]
        on = "#111111" if contrast(color, "#111111") > contrast(color, "#ffffff") else "#ffffff"
        chips.append(
            f'<button type="button" class="chip{" pale" if is_pale(color) else ""}" style="--on:{on}" '
            f'data-copy="{color}" data-label="{color}" data-hex="{color}" aria-label="{escape(name)} · Copy {color}">'
            f'<span class="bar" style="background-color:{color}">{icon.format(18, copy_path)}</span>'
            f'<span class="meta"><span class="token">{escape(name).replace("Observatory", "Observa&shy;tory")}</span></span></button>'
        )
    previous, following = CARDS[index - 1], CARDS[(index + 1) % len(CARDS)]
    title = escape(card.title)
    return f'''<div class="stories postcard-page">
  <section>
    <div class="card-head"><div><h1>{title}</h1><p class="note">{escape(card.note)}</p></div>{stamp_svg(card.motif, palette.colors[card.stamp])}</div>
    <div class="swatches">{"".join(chips)}</div>
    <div class="card-actions">
      <a class="copy-set" href="./" data-share="{title}">{icon.format(15, link_path)}<span>Share link</span></a>
      <button type="button" class="copy-set" data-copy="{escape(postcard_css(card, palette))}" data-label="{title} CSS">{icon.format(15, copy_path)}<span>Copy CSS</span></button>
    </div>
  </section>
  <nav class="pager" aria-label="Postcards">
    <a href="../{previous.slug}/">← {escape(previous.title)}</a>
    <a href="../{following.slug}/">{escape(following.title)} →</a>
  </nav>
  <p class="postcard-more">One of <a href="../../#postcards">eight postcards</a> from <a href="../../#colors">hues.la</a>. You can also <a href="../../prints/">print it</a> and mail it.</p>
</div>
'''


def copy_prints(out_dir, site):
    """Copy the PDFs and images built by print.py, or say what is missing."""
    files = [(out_dir / "pdf" / pdf, site / href) for _, _, pdf, href, _, _ in PRINTS]
    images = [image for *_, image, _ in PRINTS]
    images += [f"social-{name}.png" for name in ("home", *(card.slug for card in CARDS))]
    files += [(out_dir / "images" / name, site / "images" / name) for name in images]
    missing = []
    for source, target in files:
        if source.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        else:
            missing.append(target.name)
    if missing:
        print(
            f"Note: skipped copying {', '.join(missing)} (run studio/print.py to generate prints and images).",
            file=sys.stderr,
        )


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

    pages = Site(palette, site, studio_dir / "site")
    cards = [
        {
            "slug": card.slug,
            "title": card.title,
            "note": card.note,
            "names": card.names,
            "stamp": stamp_svg(card.motif, palette.colors[card.stamp]),
            "css": postcard_css(card, palette),
        }
        for card in CARDS
    ]
    full_names = {r["name"]: r["full_name"] for r in palette.rows if r.get("full_name")}
    descriptions = {r["name"]: r["description"] for r in palette.rows if r.get("description")}
    payload = {"colors": entries, "cards": cards, "fullNames": full_names, "descriptions": descriptions}
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    copy_js = pages.template("copy.js")
    pages.page(
        "",
        "hues.la · A field guide to Los Angeles in 75 colors",
        "Los Angeles in 75 colors, from June Gloom to 405 Brake Lights. Copy hex codes and CSS variables, send a postcard or print a poster.",
        pages.template("home.html"),
        scripts=(copy_js, pages.template("home.js", PALETTE_DATA=data)),
        tools=pages.template("home-tools.html"),
    )
    for i, card in enumerate(CARDS):
        pages.page(
            f"postcards/{card.slug}/",
            f"{card.title} · hues.la",
            card.note,
            postcard_page(i, palette),
            image=card.slug,
            image_alt=f"Postcard titled {card.title}, with an illustrated stamp and five colors: {', '.join(card.names)}",
            scripts=(copy_js,),
        )
    pages.page(
        "prints/",
        "Prints · hues.la",
        "Free Los Angeles color posters and postcards to download and print, from 6 × 4 to 20 × 30 inches.",
        prints_page(),
    )
    pages.page(
        "about/",
        "About · hues.la",
        "Why hues.la exists, how the colors were chosen and how you can use them.",
        pages.template("about.html"),
    )
    pages.page("404.html", "Page not found · hues.la", "There’s no page at this address.", pages.template("404.html"), noindex=True)

    paths = ["", *(f"postcards/{card.slug}/" for card in CARDS), "prints/", "about/"]
    urls = "".join(f"  <url><loc>{SITE_URL}{path}</loc></url>\n" for path in paths)
    (site / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n',
        encoding="utf-8",
    )
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
    (site / "pixel-sunset.svg").write_text(pages.sunset + "\n", encoding="utf-8")
    disc = palette.colors["Angels Flight"]
    (site / "favicon.svg").write_text(favicon_svg(disc), encoding="utf-8")
    (site / "favicon.ico").write_bytes(favicon_ico(disc))
    (site / "apple-touch-icon.png").write_bytes(touch_icon(palette.colors))
    copy_prints(out_dir, site)


if __name__ == "__main__":
    build_web()
