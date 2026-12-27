"""Run with python3 -m unittest discover -s tests. No fonts or API key needed."""

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import geocode, palette, sunset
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
        # Build an isolated copy with an intentionally non-derived token and reordered rows.
        self.rows[0], self.rows[1] = self.rows[1], self.rows[0]
        for i, row in enumerate(self.rows):
            row["variable"] = f"--test-{i}"
        studio = self.root / "studio"
        shutil.copytree(palette.CSV_PATH.parent, studio, ignore=shutil.ignore_patterns("__pycache__"))
        self.path = studio / "colors.csv"
        self.write_rows()
        out = self.root / "output"
        (out / "pdf").mkdir(parents=True)
        (out / "pdf/03-css-variables.pdf").touch()
        subprocess.run(
            [sys.executable, "-c", "from studio import print as p; p.web_files(); p.css()"],
            cwd=self.root,
            check=True,
        )
        css = (out / "site/los-angeles.css").read_text()
        expected = [(row["variable"], row["hex"]) for row in self.rows]
        self.assertEqual(re.findall(r"  (--[\w-]+): (#[0-9a-fA-F]{6});", css), expected)
        self.assertEqual((out / "package/los-angeles.css").read_text(), css)
        self.assertEqual((out / "los-angeles.css").read_text(), css.replace("--test-", "--la-test-"))
        entries = json.loads((out / "package/colors.json").read_text())
        self.assertEqual([(c["variable"], c["hex"]) for c in entries], expected)
        site = (out / "site/index.html").read_text()
        self.assertIn(css, site)
        svg = (out / "site/pixel-sunset.svg").read_text().strip()
        self.assertIn(svg, site)
        self.assertIn('viewBox="0 0 64 35"', svg)
        self.assertEqual(svg.count("<path "), len(sunset.BANDS))
        for name in sunset.BANDS:
            self.assertIn(renderer.COLORS[name], svg)
        data = json.loads(re.search(r"const \{colors, cards, fullNames\} = (.*);", site)[1])
        self.assertEqual(data["colors"], entries)
        self.assertEqual(data["fullNames"]["Mooncake"], "Monterey Park Mooncake")
        self.assertEqual(data["fullNames"]["PCH"], "Pacific Coast Highway")
        for text in (site, (out / "package/README.md").read_text()):
            self.assertNotIn("{{", text)
            self.assertIn("var(--test-", text)
            self.assertNotIn("var(--june-gloom)", text)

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
        locations = json.loads(dest.read_text())
        self.assertEqual([r["variable"] for r in locations], [r["variable"] for r in self.rows])

    def test_bad_tokens_and_split_collections_fail(self):
        for value in ("", "plain", "--bad token", self.rows[1]["variable"]):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "variable"):
                self.rows[0]["variable"] = value
                self.write_rows()
                palette.read_colors(self.path)
        self.rows[0], self.rows[-1] = self.rows[-1], self.rows[0]
        with self.assertRaisesRegex(ValueError, "together"):
            palette.display_groups(self.rows)

    def test_short_names_keep_their_context(self):
        rows = {r["name"]: r for r in self.rows}
        self.assertEqual(rows["Mooncake"]["hex"], "#9C6835")
        self.assertEqual(rows["LAPD Helicopter"]["hex"], "#151B22")
        self.assertEqual(rows["405 Brake Lights"]["variable"], "--405-brake-lights")
        self.assertEqual(rows["101 Headlights"]["variable"], "--101-headlights")
        for name, place in (("Queen Mary", "Long Beach"), ("Chinatown Plaza", "Central Plaza"),
                            ("Mooncake", "Monterey Park")):
            self.assertIn(place, rows[name]["full_name"])
            self.assertIn(place, geocode.QUERIES[name])

    def test_references(self):
        names = set(renderer.COLORS)
        self.assertEqual(names, set(geocode.QUERIES))
        self.assertFalse(set(sunset.BANDS) - names)
        self.assertEqual(len(renderer.CARDS), 8)
        for title, _, stamp, lineup in renderer.CARDS:
            self.assertIn(stamp, names)
            self.assertEqual(len(lineup), 5, title)
            self.assertFalse(set(lineup) - names, title)
        self.assertEqual(renderer.CARDS[-1][3].count(renderer.BRAKES), 3)
