# hues.la

A field guide to Los Angeles in 75 colors, grouped into Daytime, Golden Hour and After Dark.

This project generates the `hues.la` website, the `los-angeles.css` stylesheet and package preview, 20 × 30-inch posters, 8 × 10-inch prints, 6 × 4-inch postcards and a geocoded location dataset from one CSV file.

## How the parts fit together

All source files live in `studio/`. Everything generated goes to `output/` (gitignored).

| Path | Role |
| --- | --- |
| `studio/colors.csv` | Source of truth for all 75 colors: collection, display name, CSS variable, hex code, an optional `full_name` for search and tooltips, and the `description` shown when a color is opened on the website. |
| `studio/palette.py` | Reads and validates `colors.csv` in display order (three contiguous blocks of 25 colors). |
| `studio/site/` | Website templates, styles and scripts: a shared `layout.html`, the homepage, About and 404 pages, and the usage dialog. |
| `studio/stamps.py` | Draws the eight palette stamps once, for both the PDFs and the website. |
| `studio/icons.py` | Draws the favicon and touch icon. |
| `studio/sunset.py` | Draws the 64 × 35 pixel sunset SVG from nine colors in the palette. |
| `studio/web.py` | Holds the palette and print definitions. The eight palettes are also the printed postcards. Builds `output/site/` (homepage, one page per palette, Prints, About, 404, sitemap and robots.txt) and `output/package/` using the Python standard library only. |
| `studio/package/` | Static metadata (`package.json`, `README.md`) copied into `output/package/` alongside `los-angeles.css` and `colors.json`. |
| `studio/print.py` | Builds the PDF posters and postcards (`output/pdf/`), 72-DPI previews (`output/previews/`), 300-DPI PNGs (`output/png-300dpi/`), social and print preview images (`output/images/`), `output/comparison.png`, and the web build. |
| `studio/geocode.py` | Maps each color to a representative Los Angeles location in `output/locations.json`. |
| `studio/factcheck.py` | Fact-checks each `description` with an OpenAI model and web search. Writes `output/factcheck.json` and a review report, `output/factcheck.md`. |
| `tests/test_palette.py` | Unit tests covering CSV validation, token ordering, exports, sunset generation, geocoder config and stamp contrast. |
| `tests/test_factcheck.py` | Offline unit tests for the fact-checking script. They make no API calls. |
| `PLANNING.md` | Handoff notes, launch checklist, editorial decisions and palette changelog. Start here to pick up the project. |

## Build

Requires Python 3.11+.

Build the website and CSS package (standard library only, no fonts or PDF libraries needed):

```sh
python3 studio/print.py --web
```

`--web` copies the PDFs and images from the last print build. Run the full build at least once before deploying, or those downloads and social images will be missing.

Preview the built site locally:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory output/site
```

Build prints, previews and the website (requires `reportlab` and `pypdf` from `pyproject.toml`, macOS system fonts `HelveticaNeue.ttc` and `Bodoni 72.ttc`, `JetBrainsMono-Regular.ttf` and `JetBrainsMono-Medium.ttf` in `~/Library/Fonts`, and Poppler's `pdftocairo`):

```sh
uv sync
.venv/bin/python studio/print.py
```

Pass `--previews` to build PDFs, 72-DPI previews and the website while skipping 300-DPI PNGs:

```sh
.venv/bin/python studio/print.py --previews
```

Update `output/locations.json` (reuses cached coordinates; new queries require `GOOGLE_GEOCODER` in the environment or `.env`, see `.env.example`):

```sh
python3 studio/geocode.py
```

Fact-check the descriptions (requires `OPENAI_API_KEY` in `.env` or the environment; `.env` wins). Start with three rows to see the cost:

```sh
python3 studio/factcheck.py --limit 3
python3 studio/factcheck.py
```

The report lists contradicted, outdated and unverified descriptions first, with sources and suggested wording. The script never changes `colors.csv`. Finished rows are skipped until their name or description changes, and an interrupted run resumes. Use `--only "Name"` to check one color. New rows stop near `--budget`, which defaults to $25 per run.

## Editing colors

Edit `studio/colors.csv` to change a color's name, CSS variable, hex value or display order. Keep each collection (`Daytime`, `Golden Hour`, `After Dark`) in one contiguous block of 25 rows.

Display names are referenced by the eight palettes in `studio/web.py`, the pixel sunset in `studio/sunset.py`, `{{Color Name}}` placeholders in `studio/site/` and `studio/package/README.md`, the print studies in `studio/print.py` and the queries in `studio/geocode.py`. Run the test suite after any rename to catch broken references.

## Tests

```sh
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE).
