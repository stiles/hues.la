# hues.la

**A field guide to Los Angeles in 75 colors.**

This started with a daughter making an [8 × 10 Christmas print](posters/07-chips-daytime-print-8x10.png) for her mom. The delight was in the names. Paco’s Tacos, the 405 and a particular shade of gray sky all belonged on the same wall.

Publish the free [website](output/site/index.html) at `hues.la`, with all 75 colors, eight palettes and printable downloads. Use `hues.la` as the brand and site masthead, and keep `los-angeles.css` as the downloadable stylesheet, package and CSS-variables poster title.

## Handoff

Updated December 29, 2026. The site soft launched at [hues.la](https://hues.la) on December 28. It’s hosted on Vercel, and `www.hues.la` redirects to `hues.la`. Pushing to `main` updates the live site, and pushing another branch creates a preview.

**Where things stand**

- The website, prints and CSS package match the current colors. Finished PDFs and images are committed in `static/`, so a fresh clone can build the whole site without the Mac fonts. See [Build](#build).
- The unit tests pass. The live site also passed checks in Chromium and WebKit, Safari’s engine, at phone and desktop widths. Matt confirmed that Safari and the share sheet work on a phone, link previews look right across platforms and visits appear in Google Analytics. Nothing has been test printed.
- The descriptions are fact-checked. Running `factcheck.py` without `--only` will check the Guava Paleta row again and cost about $0.20. Pass `--only "Name"` to check a single color.

**Next steps**

1. Matt gets feedback on the colors from people who live in Los Angeles and makes a test print.
2. Make any color changes that come out of that, then announce the site widely. Names, colors and palette links stay fixed from then on.

**Decisions to keep**

- Palette lines describe scenes Angelenos know. Don’t write invented first-person memories. The About page is the personal part of the site, and Matt edits it.
- Every color in a palette should belong to its scene, even if that means changing the main 75.
- Descriptions stay closed until someone clicks a color’s name or a search matches the text. Keep the type small, let lines run the full width and underline the name in its color. Matt doesn’t want a color strip on the left edge.

## Launch checklist

### Needs Matt

Decisions and reviews, roughly in order:

- [ ] Show the [updated palette](output/previews/03-css-light.png) to a few people who live in Los Angeles and finalize the colors before launch. These pairs are the closest by CIEDE2000 distance, where lower is closer: Hollywood Sign and June Gloom (2.1), Piñata District and Olvera Street (2.3), Paco’s Tacos and 405 Brake Lights (3.4), Boyle Heights and Angels Flight (3.4), June Gloom and City Hall (3.5), Baldwin Hills and Elysian Park (3.6).
- [x] Confirm the purpose of the postcards. On the website they are now Palettes: eight sets of five colors, based on scenes Angelenos know, for people to use in their own projects. The printed postcards use the same titles, colors and stamps but leave off the text so people can write their own on the back.
- [x] Replace the first-person postcard notes in `CARDS` in [web.py](studio/web.py) with lines about each scene and its colors.
- [x] Edit the [About page](studio/site/about.html). Confirm the family is comfortable with how it mentions the gift. It uses no names or photos.
- [x] Confirm the reuse terms on the About page. The CSS and data are MIT. Prints are free for home, classroom and office use and as gifts, but not to sell. The repository’s MIT license covers the code that generates the prints.
- [ ] Make one test print and do the print checks below.
- [x] Add analytics. Google Tag Manager container `GTM-P2KB2Q62` loads Google Analytics on every page through [layout.html](studio/site/layout.html). It runs only on `hues.la` and `www.hues.la`, so previews aren’t counted. Consent mode turns off its cookies in the EU, EEA, UK and Switzerland.
- [x] Review the draft privacy note on the [About page](studio/site/about.html).
- [x] Make the GitHub repository public, since the site links to it.
- [x] Add an npm workflow and [Vercel settings](vercel.json).
- [x] Deploy to Vercel.
- [x] Connect `hues.la`, which is registered through Namecheap. Preserve existing DNS records that the site doesn’t need to change.
- [x] Test a palette link in Messages.
- [x] Try the site in Safari on a real phone, including the share sheet.
- [x] Check social previews across platforms.
- [x] Confirm that visits appear in Google Analytics.
- [ ] From the wide launch on, keep published variable names, colors and palette links unchanged.

### Done

- [x] Put the project under version control.
- [x] Apply the first nine palette changes.
- [x] Read CSS variable names and display order from [colors.csv](studio/colors.csv) across the site, package, posters and location data.
- [x] Use the pixel sunset on the main site and shorten labels that wrap.
- [x] Show the readable name, CSS variable and hex code for each color on the website.
- [x] Add the illustrated stamps to the website’s palettes. Each palette has its own page, a share link and a social preview image with its stamp, title and five colors.
- [x] Add a [Prints page](output/site/prints/index.html) with previews of the poster, 8 × 10 prints, postcard sheet and 6 × 4-inch postcards. Add a small `hues.la` credit to each print.
- [x] Make 8 × 10 prints. All 75 colors would be too small to read at that size, so there are three prints with 25 colors each, like the original gift.
- [x] Fact-check the color descriptions and show them on the website. Clicking a color’s name opens its description, and search covers the descriptions too. An AI fact check with web search supported 74 of the 75. Guava Paleta names Mateo’s on Sepulveda Boulevard, which Matt confirmed in person.
- [x] Add an About page and a note about reusing the CSS and prints.
- [x] Check the site in Chrome from 320 to 1,440 px wide and with a keyboard, including search, copying, palette links and downloads.
- [x] Add page titles, descriptions, canonical URLs, social images, `robots.txt`, `sitemap.xml`, a favicon, a touch icon and a 404 page.

## Palette draft

The [full palette](output/previews/03-css-light.png) keeps 25 colors per collection. The [CSS poster](output/previews/03-css-variables.png) uses the same order.

| Name                    | Color            | Hex       |
| ----------------------- | ---------------- | --------- |
| East LA Mural           | Deep terracotta  | `#963F30` |
| Mooncake                | Baked brown      | `#9C6835` |
| Tehrangeles Saffron     | Saffron gold     | `#D9A32B` |
| MacArthur Park          | Muted sage       | `#9BA88E` |
| Sepulveda Pass          | Chaparral        | `#626C50` |
| Santa Monica Pier       | Clear sky blue   | `#70AFD0` |
| Spanish Revival         | Spanish clay     | `#B65D3D` |
| South Seas              | Vintage teal     | `#5E776D` |
| Bradbury Building       | Antique bronze   | `#796044` |
| Getty Center            | Travertine       | `#CDB994` |
| USS Iowa                | Navy gray        | `#6F787F` |
| Vincent Thomas          | Bridge green     | `#3F927C` |
| Freeway Signs           | Sign green       | `#006B54` |
| The Wiltern             | Blue-green       | `#2FA39A` |

- **Daytime** adds Spanish Revival and MacArthur Park. Mexican Fan Palm replaces Palm Trees. Keep San Pedro’s pale blue and drop Last Light Over San Pedro.
- **Golden Hour** adds East LA Mural, Tehrangeles Saffron and Santa Monica Pier. Jacaranda replaces Jacaranda Season. Valley Crape Myrtle combines The Valley with the pink from Bougainvillea. Elote Cart, Cabrillo Beach and Thai Tea (formerly Thai Town) leave this draft.
- **After Dark** adds Mooncake (Monterey Park), Sepulveda Pass and South Seas, the [Reseda apartments](https://www.discoverlosangeles.com/things-to-do/south-seas-apartments). Koreatown moves here in gochujang red `#B43B43`. The Wiltern is the stamp on “Koreatown, bumper to bumper.” Palm Silhouettes and Koreatown Neon leave the palette.
- **Bradbury Building** replaces Dodger Blue in After Dark. Dodger Stadium stays in Daytime with the official Dodger blue, `#005A9C`.
- **Palette scenes** brought in five colors. In Golden Hour, Getty Center, USS Iowa and Vincent Thomas replace Lakers Gold, Catalina at Dusk and Fruit Cart Mango. In After Dark, Freeway Signs and The Wiltern replace Marine Layer and Bacon Dogs. The new hex codes are estimates, not official paint colors. Vincent Thomas changed from `#3AA37A` to `#3F927C` on December 29, based on the sunlit tower steel in seven daylight photos. The paint is probably Caltrans [Iridescent Green, PWB-169F](https://dot.ca.gov/-/media/dot-media/programs/engineering/documents/mets/2526-pwb-169f-a11y.pdf), but the specification doesn’t name the bridge or give color values, only a chip at the Caltrans lab.
- **LAPD Helicopter** replaces Helicopter Spotlight. The blue-black `#151B22` draws on the [black-and-white paint scheme](https://www.lapdonline.org/newsroom/helicopters-become-black-and-whites-in-the-sky/) and closes the final row of After Dark. These are personal color choices.

### Website and labels

The [main site](output/site/index.html) uses the [pixel sunset](output/site/pixel-sunset.svg). [The generator](studio/sunset.py) draws the sun, hills and palms on a 64 × 35 grid with nine palette colors. The poster keeps the title and color count.

Short labels keep their original locations. For example, Mooncake still maps to Monterey Park, Queen Mary to Long Beach and Chinatown Plaza to Central Plaza. Search also recognizes the longer names, including Pacific Coast Highway for PCH. Little Ethiopia Coffee and Little Tokyo Lanterns keep their names with shorter CSS variables, `--little-ethiopia` and `--little-tokyo`.

<details>
<summary>First nine changes before this draft</summary>

Thai Tea and Catalina at Dusk have since left the palette.

| Original color | New color | Reason |
| --- | --- | --- |
| Mariachi Plaza `#F5C542` | Backyard Swimming Pool `#36C5C5` | Mariachi Plaza is nearly identical to Golden Hour. The palette needs a bright turquoise. |
| Little Ethiopia `#D9482F` | Little Ethiopia Coffee `#6B422B` | Little Ethiopia is nearly identical to Paco’s Tacos. Coffee brown adds a color the palette lacks. |
| Chinatown `#D2382F` | Chinatown Central Plaza `#8F1D32` | Chinatown sits next to Paco’s Tacos in Daytime and looks very similar. The darker red also works as text on a light background. |
| Hansen Dam `#5A5FB0` | Pasadena Rose Float `#F2B8C6` | Adds a specific place in the San Gabriel Valley. |
| Historic Filipinotown `#8E5DB5` | Ube Ice Cream `#8E5DB5` | Ube explains the purple. |
| Thai Town `#F5822A` | Thai Tea `#F5822A` | Thai tea explains the orange. |
| Catalina Island `#0B4A61` | Catalina at Dusk `#0B4A61` | Dusk explains the dark blue water. |
| Sunshine `#EDB718` | Long Beach Queen Mary `#9E4B32` | Replaces a generic name in a crowded range of yellows with the red-brown of the Long Beach ship’s funnels. |
| Al Pastor Trompo `#E3875A` | Trompo al Pastor `#E3875A` | Puts the trompo first, as in Spanish. |

</details>

Keep the red `#D9482F` accent separate from the palette. Reserve it for large text and decoration.

Keep Paco’s Tacos unchanged because it comes from the original family print. Keep Hollywood Sign and June Gloom as two intentionally pale colors. Keep the other landscape colors that depict dusk or night, including Mount Baldy, Palos Verdes, Venice Beach and Sixth Street Bridge.

## Accessibility and print checks

- [x] Choose the dark or white copy icon with the higher WCAG contrast ratio. The lowest ratio across all 75 swatches is 4.35:1 on 405 Brake Lights.
- [x] Add a stronger outline to the nine palest swatches on the website and prints, including 101 Headlights, Hollywood Sign and June Gloom.
- [x] Use dark lettering on the Angels Flight stamp and enlarge “LOS ANGELES” on all stamps from about 5.3 to 6 pt on the 6 × 4-inch cards. Every stamp has at least 4.5:1 contrast, which a test now checks.
- [x] Increase mobile palette labels from 11 to 12 px (11 px on the narrowest phones).
- [x] Add notes to the usage guide about text contrast, color vision deficiencies, personal interpretation and endorsement. The build counts how many colors reach 4.5:1 on the paper background, currently 30.
- [ ] Make one test print. Check the smallest labels, especially `--griffith-observatory` (about 13.5 pt at full size), the gray hex codes, the pale swatches, the 6.6 pt hex codes on the 8 × 10 prints and the stamp lettering on the postcards.
- [ ] On the same print, compare East LA Mural with Queen Mary, Freeway Signs with Sawtelle, Piñata District with Olvera Street, and the other close pairs in the checklist above. Mooncake and Little Ethiopia Coffee are far enough apart (16.3) that they should be fine.

## Details to preserve

- Keep the warm paper background, swatches and three collections: Daytime, Golden Hour and After Dark.
- Keep names and hex codes outside the swatches on the website and the main poster.
- Search, copying and CSS downloads already work. Keep the main download at `/los-angeles.css`.
- Keep the five colors in each palette distinct and tied to the scene. In every set, the closest pair is at least 11 apart by CIEDE2000. In a simulation of red-green color blindness, every set stays at about 9 or higher except “I’m 20 minutes out” (6.8, The 405 and Freeway Signs) and “A battleship in San Pedro” (7.2, USS Iowa and Vincent Thomas).
- Publish the unprefixed stylesheet from [output/site/los-angeles.css](output/site/los-angeles.css).
- Keep the original family gift and [other design studies](output/comparison.png) in the studio archive unless the family wants to publish them. Agree on family credit before adding names or photos.
- If the number of colors changes, update the counts in the site, package and prints, and check the poster layout.

## Build

Edit [colors.csv](studio/colors.csv) to set each color’s collection, display name, CSS variable and hex value. Move whole rows to change the order. Keep each collection in one block of 25. A spelling change in `name` leaves `variable` alone. Use the optional `full_name` column for the longer name shown on hover and matched by search.

[web.py](studio/web.py) defines the palettes, which are also the printed postcards, and the Prints page. It and [print.py](studio/print.py) select colors by display name for the eight palettes and smaller design studies. If a name changes, check those references, the sunset colors in [sunset.py](studio/sunset.py), the `{{Color Name}}` placeholders in [the site templates](studio/site/) and the [package guide](studio/package/README.md), and the query in [geocode.py](studio/geocode.py).

Use Python 3.11+ with the dependencies in [pyproject.toml](pyproject.toml) (`reportlab` and `pypdf`). Print rendering also needs macOS system fonts, JetBrains Mono Regular and Medium, and Poppler's `pdftocairo`. Rebuilding only the website (`--web`) uses the Python standard library alone.

```sh
npm run dev      # serve the site at localhost:8000, rebuild on save and reload the browser
npm run build    # build the website and CSS package
npm run prints   # rebuild the prints, images and website (Mac only)
npm test
```

After changing a color, name or palette, run `npm run prints` and commit the updated `static/` folder. The web build warns, and a test fails, if the prints don’t match the current colors. Changes to the drawing code don’t trigger that warning, so rebuild the prints after those too.

To build PDFs, 72-DPI previews and the website without 300-DPI PNGs, run `npm run prints -- --previews`. The regular build includes the sunset in the page and saves `output/site/pixel-sunset.svg`.

Run `python3 studio/geocode.py` to update the local location data. It reuses cached queries. New queries use the Google Geocoding API (set `GOOGLE_GEOCODER` in the environment or `.env`). Region names such as East LA Mural and Valley Crape Myrtle use representative locations.

## After launch

Consider a separate collection covering parts of Los Angeles County that are missing or underrepresented: more of the San Fernando and San Gabriel valleys, East Los Angeles and the Gateway Cities. Other possibilities include Little Armenia, Glendale, Pico-Union, West Hollywood and Cambodia Town. Ask residents to name specific things they see in their neighborhoods. For a Tongva place such as Kuruvungna Springs, seek input from people connected to that place. Ballona Creek (tidal slate, `#597D89`) and Abbot Kinney (dusty coral, `#CE8B7C`) were considered for the main palette and could go here. Future postcards could also focus on South LA, the Valley or the eastern part of the county.
