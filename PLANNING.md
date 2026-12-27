# los-angeles.css

**75 colors of Los Angeles, from June Gloom to Coyote Eyes.**

This started with a daughter making an [8 × 10 Christmas print](posters/07-chips-daytime-print-8x10.png) for her mom. The delight was in the names. Paco’s Tacos, the 405 and a particular shade of gray sky all belonged on the same wall.

Publish the free [website](output/site/index.html) at `hues.la`, with all 75 colors, eight postcards and printable downloads. Keep `los-angeles.css` as the heading on the site and poster, and use `hues.la` as the address.

## Launch checklist

- [x] Put the project under version control.
- [ ] Apply the palette changes below, then show the palette to a few people who live in Los Angeles and finalize the colors before launch.
- [ ] Save the final CSS variable names and display order in [colors.csv](studio/colors.csv). After launch, keep published variable names and colors unchanged.
- [ ] Show the readable name, CSS variable and hex code for each color on the website.
- [ ] Add the illustrated stamps to the website’s postcards. Give each postcard a link and a social preview image showing its stamp, title and five colors.
- [ ] Add a print section with previews of the [20 × 30 poster](output/pdf/03-css-variables.pdf) and the [postcard sheet](output/pdf/04-postcards.pdf). Also offer the [individual 6 × 4-inch postcards](output/pdf/postcard-fronts-6x4.pdf). Add a small `hues.la` credit to the prints.
- [ ] Complete the accessibility and print checks below.
- [ ] Add a short note explaining how people can reuse the CSS and the prints.
- [ ] Check the site on a phone and with a keyboard. Test search, copying, postcard links and downloads.
- [ ] Deploy only `output/site/` to a static host. Check the preview, then connect `hues.la`, which is registered through Namecheap. Preserve existing DNS records that the site doesn’t need to change.

## Palette changes

Keep 75 colors, with 25 in each collection. Make the following eight changes before the first release and leave the other 67 colors unchanged.

| Current color | New color | Reason |
| --- | --- | --- |
| Mariachi Plaza `#F5C542` | Backyard Swimming Pool `#36C5C5` | Mariachi Plaza is nearly identical to Golden Hour. The palette needs a bright turquoise. |
| Little Ethiopia `#D9482F` | Little Ethiopia Coffee `#6B422B` | Little Ethiopia is nearly identical to Paco’s Tacos. Coffee brown adds a color the palette lacks. |
| Chinatown `#D2382F` | Chinatown Central Plaza `#8F1D32` | Chinatown sits next to Paco’s Tacos in Daytime and looks very similar. The darker red also works as text on a light background. |
| Hansen Dam `#5A5FB0` | Pasadena Rose Float `#F2B8C6` | Adds a specific place in the San Gabriel Valley. |
| Historic Filipinotown `#8E5DB5` | Ube Ice Cream `#8E5DB5` | Ube explains the purple. |
| Thai Town `#F5822A` | Thai Tea `#F5822A` | Thai tea explains the orange. |
| Catalina Island `#0B4A61` | Catalina at Dusk `#0B4A61` | Dusk explains the dark blue water. |
| Sunshine `#EDB718` | Long Beach Queen Mary `#9E4B32` | Replaces a generic name in a crowded range of yellows with the red-brown of the Long Beach ship’s funnels. |

- [ ] Apply these changes to `studio/colors.csv` and update every reference to the old names in `studio/print.py`, including display order, postcards and the sunset illustration. Update the collision example `--sunshine` in `studio/package/README.md`.
- [ ] Review the Golden Hour order after adding Pasadena Rose Float and Little Ethiopia Coffee. Keep the rest of its progression from blue mountains through purple, pink, orange and yellow to the ocean wherever the new colors allow.
- [ ] Review “A pink box of conchas,” which currently uses Sunshine as its fifth color. Choose a color that fits the postcard if the Queen Mary red-brown doesn’t.
- [ ] Keep the current red `#D9482F` for the heading accent and selected tab underline. Define it separately from Little Ethiopia on the website and in the light poster. Use it for large text and decoration; smaller text needs a darker color.

Keep Paco’s Tacos unchanged because it comes from the original family print. Keep Hollywood Sign and June Gloom as two intentionally pale colors. Keep the other landscape colors that depict dusk or night, including Mount Baldy, Palos Verdes, Venice Beach and Sixth Street Bridge.

## Accessibility and print checks

- [ ] Fix the copy icon colors in `studio/site.html`. The `contrast()` function currently uses a weighted average of RGB values. Calculate the WCAG contrast ratios for dark and white icons and choose the higher one. Seven swatches currently have white icons below 3:1: LAX Pylons, Thai Tea (currently Thai Town), Last Light Over San Pedro, Randy’s Donuts, Downtown Skyline, Guava Paleta and Metro K Line.
- [ ] Add a slightly stronger outline to pale swatches on the website and poster. The website’s current outline is only 4% black. Check Headlights on the 101, Hollywood Sign and June Gloom.
- [ ] Use dark lettering on the Angels Flight postcard stamp. Slightly enlarge the “LOS ANGELES” lettering on all stamps, which is about 5.3 pt on the 6 × 4-inch cards. Also check stamp contrast on Cabrillo Beach and Brake Lights on the 405.
- [ ] Make one test print. Check the smallest labels, especially `--last-light-over-san-pedro` (about 11 pt at full size), the gray hex codes and the pale swatches.
- [ ] On the same print, check the new colors and the remaining close pairs: Catalina at Dusk and Port of LA, and Piñata District and Olvera Street.
- [ ] Check mobile postcard labels, which are currently 11 px, and increase their size if they’re hard to read.
- [ ] Add a short usage note asking people to check text contrast before using these colors on their own sites. Only 25 of the current 75 colors reach 4.5:1 as text on the paper background. Recommend labels or patterns when using the palette for charts, maps or status indicators, because some colors look alike to people with color vision deficiencies.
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

Edit [colors.csv](studio/colors.csv), [print.py](studio/print.py) or [site.html](studio/site.html), then regenerate `output/`. The print script also contains the display order and postcard lineups.

Use Python 3.11+ on macOS with ReportLab and pypdf. The renderer also needs Poppler, the Mac system fonts and JetBrains Mono Regular and Medium.

```sh
python3 studio/print.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory output/site
```

Add a `--web` option to `studio/print.py` so website changes can be rebuilt without rerendering the posters.

## After launch

Consider a separate collection covering parts of Los Angeles County that are missing or underrepresented: the San Fernando Valley, more of the San Gabriel Valley, East Los Angeles and the Gateway Cities. Other possibilities include Tehrangeles, Little Armenia, Glendale, MacArthur Park, Pico-Union, West Hollywood and Cambodia Town. Ask residents to name specific things they see in their neighborhoods. For a Tongva place such as Kuruvungna Springs, seek input from people connected to that place. Future postcards could also focus on South LA, the Valley or the eastern part of the county.

The current palette has many reds, oranges, yellows and dark blue-greens. A later collection could add more browns, greens and light blues. Candidates:

| Name                    | Color            | Hex       |
| ----------------------- | ---------------- | --------- |
| East LA mural           | Deep terracotta  | `#963F30` |
| Monterey Park mooncake  | Dark brown       | `#654332` |
| Tehrangeles saffron     | Saffron gold     | `#D9A32B` |
| MacArthur Park          | Muted sage       | `#9BA88E` |
| Sepulveda Pass          | Chaparral        | `#626C50` |
| Santa Monica Pier       | Clear sky blue   | `#70AFD0` |
| Spanish Revival         | Spanish clay     | `#B65D3D` |
