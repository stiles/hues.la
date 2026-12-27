# los-angeles.css

**75 colors of Los Angeles, from June Gloom to Coyote Eyes.**

This started with a daughter making an [8 × 10 Christmas print](posters/07-chips-daytime-print-8x10.png) for her mom. The delight was in the names. Paco’s Tacos, the 405 and a particular shade of gray sky all belonged on the same wall.

Publish the free [website](output/site/index.html) at `hues.la`, with all 75 colors, eight postcards and printable downloads. Keep `los-angeles.css` as the heading on the site and poster, and use `hues.la` as the address.

## Launch checklist

- [x] Put the project under version control.
- [x] Apply the first nine palette changes.
- [ ] Show the [updated palette](output/previews/03-css-light.png) to a few people who live in Los Angeles and finalize the colors before launch.
- [x] Read CSS variable names and display order from [colors.csv](studio/colors.csv) across the site, package, posters and location data.
- [ ] Review the pixel sunset in the full site and check the close color pairs below. After launch, keep published variable names and colors unchanged.
- [ ] Show the readable name, CSS variable and hex code for each color on the website.
- [ ] Add the illustrated stamps to the website’s postcards. Give each postcard a link and a social preview image showing its stamp, title and five colors.
- [ ] Add a print section with previews of the [20 × 30 poster](output/pdf/03-css-variables.pdf) and the [postcard sheet](output/pdf/04-postcards.pdf). Also offer the [individual 6 × 4-inch postcards](output/pdf/postcard-fronts-6x4.pdf). Add a small `hues.la` credit to the prints.
- [ ] Complete the accessibility and print checks below.
- [ ] Add a short note explaining how people can reuse the CSS and the prints.
- [ ] Check the site on a phone and with a keyboard. Test search, copying, postcard links and downloads.
- [ ] Deploy only `output/site/` to a static host. Check the preview, then connect `hues.la`, which is registered through Namecheap. Preserve existing DNS records that the site doesn’t need to change.

## Palette draft

The [full palette](output/previews/03-css-light.png) keeps 25 colors per collection. The [draft comparison](output/review/palette-draft.png) shows the eight additions below, the tree names, Koreatown and LAPD Helicopter.

| Name                    | Color            | Hex       |
| ----------------------- | ---------------- | --------- |
| East LA Mural           | Deep terracotta  | `#963F30` |
| Monterey Park Mooncake  | Dark brown       | `#654332` |
| Tehrangeles Saffron     | Saffron gold     | `#D9A32B` |
| MacArthur Park          | Muted sage       | `#9BA88E` |
| Sepulveda Pass          | Chaparral        | `#626C50` |
| Santa Monica Pier       | Clear sky blue   | `#70AFD0` |
| Spanish Revival         | Spanish clay     | `#B65D3D` |
| South Seas              | Vintage teal     | `#5E776D` |

- **Daytime** adds Spanish Revival and MacArthur Park. Mexican Fan Palm replaces Palm Trees. Keep San Pedro’s pale blue and drop Last Light Over San Pedro.
- **Golden Hour** adds East LA Mural, Tehrangeles Saffron and Santa Monica Pier. Jacaranda replaces Jacaranda Season. Valley Crape Myrtle combines The Valley with the pink from Bougainvillea. Elote Cart, Cabrillo Beach and Thai Tea (formerly Thai Town) leave this draft.
- **After Dark** adds Monterey Park Mooncake, Sepulveda Pass and South Seas, the [Reseda apartments](https://www.discoverlosangeles.com/things-to-do/south-seas-apartments). Koreatown moves here in gochujang red `#B43B43`. It’s the only Koreatown swatch. The Wiltern remains the stamp on “After the encore.” Palm Silhouettes and Koreatown Neon leave the palette.
- **LAPD Helicopter** replaces Helicopter Spotlight. The blue-black `#151B22` draws on the [black-and-white paint scheme](https://www.lapdonline.org/newsroom/helicopters-become-black-and-whites-in-the-sky/) and closes the final row of After Dark. These are personal color choices.

### Decisions to review

- [ ] Compare Monterey Park Mooncake with Little Ethiopia Coffee on paper. Try a lighter baked brown `#9C6835` if the two look too similar. Also compare East LA Mural and Long Beach Queen Mary.
- [ ] Review the [helicopter options](output/review/lapd.png) in the last row. Other candidates are patrol black `#161719`, patrol white `#F5F5F2`, insignia gold `#B69A55`, Air Support midnight blue `#243D59` and aircraft silver `#B8BEC3`.
- [x] The preferred direction is the [pixel sunset](output/review/pixel-sunset.svg). [The Python generator](studio/header_study.py) draws the sun, hills and palms on a 64 × 35 grid in nine palette colors. See the [full website preview](output/review/pixel-site/index.html) and [header comparison](output/review/headers.html). The main poster still uses type and the color count.

<details>
<summary>First nine changes before this draft</summary>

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

Keep the red `#D9482F` accent separate from the palette. Reserve it for large text and decoration. “A pink box of conchas” ends with Little Ethiopia Coffee.

Keep Paco’s Tacos unchanged because it comes from the original family print. Keep Hollywood Sign and June Gloom as two intentionally pale colors. Keep the other landscape colors that depict dusk or night, including Mount Baldy, Palos Verdes, Venice Beach and Sixth Street Bridge.

## Accessibility and print checks

- [x] Choose the dark or white copy icon with the higher WCAG contrast ratio. The lowest ratio across all 75 swatches is 4.35:1 on Brake Lights on the 405.
- [ ] Add a slightly stronger outline to pale swatches on the website and poster. The website’s current outline is only 4% black. Check Headlights on the 101, Hollywood Sign and June Gloom.
- [ ] Use dark lettering on the Angels Flight postcard stamp. Slightly enlarge the “LOS ANGELES” lettering on all stamps, which is about 5.3 pt on the 6 × 4-inch cards. Also check stamp contrast on Port of LA and Brake Lights on the 405.
- [ ] Make one test print. Check the smallest labels, especially `--chinatown-central-plaza` and `--brake-lights-on-the-405` (about 12 pt at full size), the gray hex codes and the pale swatches.
- [ ] On the same print, check the new colors and the remaining close pairs: Catalina at Dusk and Port of LA, and Piñata District and Olvera Street.
- [ ] Check mobile postcard labels, which are currently 11 px, and increase their size if they’re hard to read.
- [ ] Add a short usage note asking people to check text contrast before using these colors on their own sites. Only 30 of the current 75 colors reach 4.5:1 as text on the paper background. Recommend labels or patterns when using the palette for charts, maps or status indicators, because some colors look alike to people with color vision deficiencies.
- [ ] Add a sentence to the usage guide saying that the palette is a personal interpretation of Los Angeles and that team and business names don’t imply endorsement.

## Details to preserve

- Keep the warm paper background, swatches and three collections: Daytime, Golden Hour and After Dark.
- Keep names and hex codes outside the swatches on the website and the main poster.
- Search, copying and CSS downloads already work. Keep the main download at `/los-angeles.css`.
- Keep all three red stops in the “I’m five minutes away” postcard and its CSS gradient.
- Publish the unprefixed stylesheet from [output/site/los-angeles.css](output/site/los-angeles.css). The earlier prefixed version is [output/los-angeles.css](output/los-angeles.css).
- Keep the original family gift and [other design studies](output/comparison.png) in the studio archive unless the family wants to publish them. Agree on family credit before adding names or photos.
- If the number of colors changes, update the counts in the site, package and prints, and check the poster layout.

## Build

Edit [colors.csv](studio/colors.csv) to set each color’s collection, display name, CSS variable and hex value. Move whole rows to change the order. Keep each collection in one block of 25. A spelling change in `name` leaves `variable` alone.

[print.py](studio/print.py) selects colors by display name for the eight postcards and smaller design studies. If a name changes, check those references, the `{{Color Name}}` placeholders in [site.html](studio/site.html) and the [package guide](studio/package/README.md), and the query in [geocode.py](studio/geocode.py).

Use Python 3.11+ on macOS with ReportLab and pypdf. The renderer also needs Poppler, the Mac system fonts and JetBrains Mono Regular and Medium.

```sh
python3 -m unittest discover -s tests
python3 studio/print.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory output/site
```

Run `python3 studio/header_study.py` after the print build to recreate the header comparison, standalone SVG and full website preview under `output/review/`.

Run `python3 studio/geocode.py` to update the local location data. It reuses cached queries. New queries use the Google Geocoding API. Region names such as East LA Mural and Valley Crape Myrtle use representative locations.

Add a `--web` option to `studio/print.py` so website changes can be rebuilt without rerendering the posters.

## After launch

Consider a separate collection covering parts of Los Angeles County that are missing or underrepresented: more of the San Fernando and San Gabriel valleys, East Los Angeles and the Gateway Cities. Other possibilities include Little Armenia, Glendale, Pico-Union, West Hollywood and Cambodia Town. Ask residents to name specific things they see in their neighborhoods. For a Tongva place such as Kuruvungna Springs, seek input from people connected to that place. Future postcards could also focus on South LA, the Valley or the eastern part of the county.
