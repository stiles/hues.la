"""Run with python3 -m unittest discover -s tests. No fonts, PDF libs, or API key needed."""

import csv
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from studio import geocode, palette, stamps, sunset, web
from studio import print as renderer


class PaletteTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "colors.csv"
        self.rows = palette.read_colors()

    def write_rows(self):
        with self.path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(self.rows)

    def test_csv_order_and_custom_variable_reach_exports(self):
        # Build directly in-process with an intentionally non-derived token and reordered rows.
        self.rows[0], self.rows[1] = self.rows[1], self.rows[0]
        for i, row in enumerate(self.rows):
            row["variable"] = f"--test-{i}"
        self.write_rows()
        out = self.root / "output"
        static = self.root / "static"
        static.mkdir()
        (static / "los-angeles.pdf").write_bytes(b"%PDF-test")

        custom = palette.load_palette(self.path)
        web.build_web(custom, out_dir=out, static_dir=static)

        css = (out / "site/los-angeles.css").read_text(encoding="utf-8")
        expected = [(row["variable"], row["hex"]) for row in self.rows]
        self.assertEqual(re.findall(r"  (--[\w-]+): (#[0-9a-fA-F]{6});", css), expected)
        self.assertEqual((out / "package/los-angeles.css").read_text(encoding="utf-8"), css)
        self.assertEqual((out / "site/los-angeles.pdf").read_bytes(), b"%PDF-test")
        csv_rows = list(csv.DictReader((out / "site/los-angeles.csv").read_text(encoding="utf-8").splitlines()))
        self.assertEqual([(r["variable"], r["hex"]) for r in csv_rows], expected)
        entries = json.loads((out / "package/colors.json").read_text(encoding="utf-8"))
        self.assertEqual([(c["variable"], c["hex"]) for c in entries], expected)
        site = (out / "site/index.html").read_text(encoding="utf-8")
        self.assertIn(css, site)
        self.assertIn('href="https://github.com/stiles/hues.la"', site)
        self.assertIn('href="https://mattstiles.me/"', site)
        self.assertIn('href="los-angeles.csv"', site)
        self.assertIn('href="prints/"', site)
        self.assertNotIn("Christmas print", site)
        self.assertNotIn("<select", site)
        self.assertIn(f"--ink:var({custom.variables['LAPD Helicopter']})", site)
        self.assertIn(f"--muted:var({custom.variables['The 405']})", site)
        svg = (out / "site/pixel-sunset.svg").read_text(encoding="utf-8").strip()
        self.assertIn(svg, site)
        self.assertIn('viewBox="0 0 64 35"', svg)
        self.assertEqual(svg.count("<path "), len(sunset.BANDS))
        for name in sunset.BANDS:
            self.assertIn(custom.colors[name], svg)
        data = json.loads(re.search(r"const \{colors, cards, fullNames, descriptions\} = (.*);", site)[1])
        self.assertEqual(data["colors"], entries)
        self.assertEqual(data["fullNames"]["Mooncake"], "Monterey Park Mooncake")
        self.assertEqual(data["fullNames"]["PCH"], "Pacific Coast Highway")
        self.assertEqual(data["descriptions"], {row["name"]: row["description"] for row in self.rows})
        for text in (site, (out / "package/README.md").read_text(encoding="utf-8")):
            self.assertNotIn("{{", text)
            self.assertIn("var(--test-", text)
            self.assertNotIn("var(--june-gloom)", text)

    def test_web_build_without_prebuilt_pdf_does_not_crash(self):
        out = self.root / "output"
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            web.build_web(out_dir=out, static_dir=self.root / "missing")
        self.assertTrue((out / "site/index.html").exists())
        self.assertFalse((out / "site/los-angeles.pdf").exists())
        self.assertIn("skipped copying los-angeles.pdf", stderr.getvalue())

    def test_committed_prints_are_complete_and_current(self):
        for _, href in web.print_files():
            self.assertTrue((web.STATIC / href).exists(), href)
        saved = (web.STATIC / "fingerprint.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(saved, web.prints_fingerprint(palette.load_palette()), "Run npm run prints")

    def test_changed_color_warns_about_old_prints(self):
        self.rows[0]["hex"] = "#010203"
        self.write_rows()
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            web.build_web(palette.load_palette(self.path), out_dir=self.root / "output")
        self.assertIn("prints don't match", stderr.getvalue())

    def test_pages_links_and_metadata(self):
        out = self.root / "output"
        for name in ("pdf", "images"):
            (out / name).mkdir(parents=True)
        for _, _, pdf, _, image, _ in web.PRINTS:
            (out / "pdf" / pdf).write_bytes(b"%PDF-test")
            (out / "images" / image).write_bytes(b"png")
        for name in ("home", *(card.slug for card in web.CARDS)):
            (out / f"images/social-{name}.png").write_bytes(b"png")
        pal = palette.load_palette()
        static = self.root / "static"
        web.update_static(pal, out, static)
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            web.build_web(pal, out_dir=out, static_dir=static)
        self.assertEqual(stderr.getvalue(), "")
        site = out / "site"

        pages = sorted(site.rglob("*.html"))
        self.assertEqual(len(pages), 4 + len(web.CARDS))
        for page in pages:
            html = page.read_text(encoding="utf-8")
            with self.subTest(page=str(page.relative_to(site))):
                self.assertNotRegex(html, r"__[A-Z_]+__|\{\{")
                self.assertEqual(html.count("<h1"), 1)
                self.assertEqual(html.count("gtm.js?id=GTM-P2KB2Q62"), 1)
                self.assertNotIn('src="https://www.googletagmanager.com', html)
                # Google ignores consent defaults that are set after other commands.
                self.assertLess(html.index("gtag('consent', 'default'"), html.index("gtag('js'"))
                image = re.search(r'property="og:image" content="https://hues\.la/([^"]+)"', html)[1]
                self.assertTrue((site / image).exists())
                # Skip links that the page's own script builds, and example markup in <pre>.
                markup = re.sub(r"<script>.*?</script>|<pre>.*?</pre>", "", html, flags=re.S)
                for link in re.findall(r'(?:href|src)="([^"]+)"', markup):
                    path = link.partition("#")[0]
                    if not path or ":" in path:
                        continue
                    target = site / path[1:] if path.startswith("/") else page.parent / path
                    if path.endswith("/"):
                        target /= "index.html"
                    self.assertTrue(target.exists(), link)

        home = (site / "index.html").read_text(encoding="utf-8")
        about = (site / "about/index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="canonical" href="https://hues.la/">', home)
        self.assertIn("<dialog", about)
        self.assertIn('href="#usage"', about)
        self.assertIn('href="../about/#reuse"', about)
        self.assertIn("noindex", (site / "404.html").read_text(encoding="utf-8"))
        sitemap = (site / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(sitemap.count("<loc>"), 3 + len(web.CARDS))
        self.assertNotIn("404", sitemap)
        traffic = (site / "palettes/im-20-minutes-out/index.html").read_text(encoding="utf-8")
        self.assertIn("<title>“I’m 20 minutes out” · hues.la</title>", traffic)
        self.assertIn('property="og:title" content="“I’m 20 minutes out”"', traffic)
        self.assertIn("--stripes: linear-gradient", traffic)
        self.assertEqual(traffic.count('<span class="hex">'), 5)

    def test_geocoder_uses_csv_tokens_without_network(self):
        self.rows = [row for row in self.rows if geocode.QUERIES[row["name"]] is None][:2]
        self.rows.reverse()
        self.rows[0]["variable"] = "--test"
        self.write_rows()
        dest = self.root / "locations.json"
        with patch.object(geocode, "get_api_key", side_effect=AssertionError), patch.object(
            sys, "argv", ["geocode.py", "--input", str(self.path), "--output", str(dest)]
        ), patch("builtins.print"):
            geocode.main()
        locations = json.loads(dest.read_text(encoding="utf-8"))
        self.assertEqual([r["variable"] for r in locations], [r["variable"] for r in self.rows])

    def test_geocoder_reads_dotenv_without_shell(self):
        env_file = self.root / ".env"
        env_file.write_text('# comment\nexport GOOGLE_GEOCODER="secret-key-123"\n', encoding="utf-8")
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(geocode.get_api_key(env_file), "secret-key-123")
            with self.assertRaises(geocode.GeocodeError):
                geocode.get_api_key(self.root / "missing.env")

    def test_bad_tokens_split_collections_and_malformed_rows_fail(self):
        for value in ("", "plain", "--bad token", self.rows[1]["variable"]):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "variable"):
                self.rows[0]["variable"] = value
                self.write_rows()
                palette.read_colors(self.path)

        # Untrimmed full_name
        self.rows = palette.read_colors()
        self.rows[0]["full_name"] = " Hollywood Sign "
        self.write_rows()
        with self.assertRaisesRegex(ValueError, "full_name"):
            palette.read_colors(self.path)

        # Extra unquoted column
        self.rows = palette.read_colors()
        self.write_rows()
        with self.path.open("a", encoding="utf-8") as file:
            file.write("Daytime,Extra,--extra,#112233,,,overflow\n")
        with self.assertRaisesRegex(ValueError, "extra column"):
            palette.read_colors(self.path)

        # Split collection
        self.rows = palette.read_colors()
        self.rows[0], self.rows[-1] = self.rows[-1], self.rows[0]
        with self.assertRaisesRegex(ValueError, "together"):
            palette.display_groups(self.rows)

    def test_sunset_validates_band_count(self):
        with self.assertRaisesRegex(ValueError, "9 sky colors"):
            sunset.pixel_sunset(["#000000"] * 3)

    def test_short_names_keep_their_context(self):
        rows = {r["name"]: r for r in self.rows}
        self.assertEqual(rows["Mooncake"]["hex"], "#9C6835")
        self.assertEqual(rows["LAPD Helicopter"]["hex"], "#151B22")
        self.assertEqual(rows["405 Brake Lights"]["variable"], "--405-brake-lights")
        self.assertEqual(rows["101 Headlights"]["variable"], "--101-headlights")
        for name, place in (
            ("Queen Mary", "Long Beach"),
            ("Chinatown Plaza", "Central Plaza"),
            ("Mooncake", "Monterey Park"),
        ):
            self.assertIn(place, rows[name]["full_name"])
            self.assertIn(place, geocode.QUERIES[name])

    def test_references_and_stamp_contrast(self):
        pal = palette.load_palette()
        names = set(pal.colors)
        self.assertEqual(names, set(geocode.QUERIES))
        self.assertFalse(set(sunset.BANDS) - names)
        self.assertFalse({n for row in renderer.FIELD for n in row} - names)
        self.assertFalse({n for group in renderer.STRIPS.values() for n in group} - names)
        self.assertEqual(len(web.CARDS), 8)
        self.assertEqual(len({card.slug for card in web.CARDS}), 8)
        for card in web.CARDS:
            self.assertRegex(card.slug, r"^[a-z0-9]+(-[a-z0-9]+)*$")
            self.assertEqual(len(set(card.names)), 5, card.title)
            self.assertFalse({card.stamp, *card.names} - names, card.title)
            accent = pal.colors[card.stamp]
            self.assertGreaterEqual(palette.contrast(accent, stamps.stamp_ink(accent)), 4.5, card.title)
            # Every motif draws something beyond the shared stamp frame.
            self.assertGreater(len(stamps.stamp_svg(card.motif, accent)), len(stamps.stamp_svg(None, accent)), card.title)
        # Bright stamps get dark ink; dark stamps stay light.
        self.assertEqual(palette.type_color(pal.colors["Angels Flight"]), "#090B0C")
        self.assertEqual(palette.type_color(pal.colors["405 Brake Lights"]), "#090B0C")
        self.assertEqual(palette.type_color(pal.colors["Port of LA"]), palette.WHITE)
        self.assertEqual(palette.type_color(pal.colors["Griffith Park"]), palette.WHITE)
