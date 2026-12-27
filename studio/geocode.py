"""Geocode the locations in colors.csv with Google's Geocoding API.

Usage: python3 studio/geocode.py [--refresh]
Reads GOOGLE_GEOCODER from the environment, or from ~/.zshrc if unset.
"""

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "studio/colors.csv"
OUTPUT = ROOT / "output/locations.json"
ENDPOINT = "https://maps.googleapis.com/maps/api/geocode/json"

# Southern California, including Catalina Island and Mount Baldy.
SOUTH, WEST, NORTH, EAST = 33.15, -119.10, 34.90, -117.40

# None marks colors without a specific location.
QUERIES = {
    # Daytime
    "Paco’s Tacos": "Paco's Tacos, Los Angeles, CA, USA",
    "Echo Park Lake": "Echo Park Lake, Los Angeles, CA, USA",
    "Hollywood Sign": "Hollywood Sign, Los Angeles, CA, USA",
    "Palm Trees": None,
    "Taco Truck": None,
    "Piñata District": "Piñata District, Los Angeles, CA, USA",
    "Union Station": "Los Angeles Union Station, 800 N Alameda St, Los Angeles, CA, USA",
    "Randy’s Donuts": "Randy's Donuts, 805 W Manchester Blvd, Inglewood, CA, USA",
    "Chinatown": "Chinatown, Los Angeles, CA, USA",
    "June Gloom": None,
    "Griffith Park": "Griffith Park, Los Angeles, CA, USA",
    "Boyle Heights": "Boyle Heights, Los Angeles, CA, USA",
    "Sunshine": None,
    "Koreatown": "Koreatown, Los Angeles, CA, USA",
    "Dodger Stadium": "Dodger Stadium, Los Angeles, CA, USA",
    # Google places "Los Angeles River" in Westchester; the bike path follows the river.
    "LA River": "Los Angeles River Bike Path, Los Angeles, CA, USA",
    "The 405": "Interstate 405, Los Angeles, CA, USA",
    "Crenshaw Boulevard": "Crenshaw Boulevard, Los Angeles, CA, USA",
    "Watts Towers": "Watts Towers, Los Angeles, CA, USA",
    "Sawtelle": "Sawtelle, Los Angeles, CA, USA",
    "Venice Beach": "Venice Beach, Ocean Front Walk, Venice, CA 90291, USA",
    "Baldwin Hills": "Baldwin Hills, Los Angeles, CA, USA",
    "San Pedro": "San Pedro, Los Angeles, CA, USA",
    "Leimert Park": "Leimert Park, Los Angeles, CA, USA",
    "The Valley": "San Fernando Valley, CA, USA",
    # Golden Hour
    "Mount Baldy": "Mount San Antonio, CA, USA",
    "San Gabriel Mountains": "San Gabriel Mountains, CA, USA",
    "Hansen Dam": "Hansen Dam, Lake View Terrace, CA, USA",
    "Jacaranda Season": None,
    "Historic Filipinotown": "Historic Filipinotown, Los Angeles, CA, USA",
    "Sunset Boulevard": "Sunset Boulevard, Los Angeles, CA, USA",
    "Bougainvillea": None,
    "Olvera Street": "Olvera Street, Los Angeles, CA, USA",
    "Pink Conchas": None,
    "Guava Paleta": None,
    "Little Ethiopia": "Little Ethiopia, Los Angeles, CA, USA",
    "Angels Flight": "Angels Flight, Los Angeles, CA, USA",
    "Thai Town": "Thai Town, Los Angeles, CA, USA",
    "California Poppies": None,
    "Fruit Cart Mango": None,
    "Lakers Gold": "Crypto.com Arena, Los Angeles, CA, USA",
    "Golden Hour": None,
    "Elote Cart": None,
    "Dockweiler Beach": "Dockweiler State Beach, Playa del Rey, CA, USA",
    "Salt Air": None,
    "Lifeguard Towers": None,
    "Cabrillo Beach": "Cabrillo Beach, San Pedro, CA, USA",
    "Pacific Coast Highway": "Pacific Coast Highway, Santa Monica, CA, USA",
    "Catalina Island": "Santa Catalina Island, CA, USA",
    "Palos Verdes": "Palos Verdes Peninsula, CA, USA",
    # After Dark
    "Brake Lights on the 405": "Interstate 405, Los Angeles, CA, USA",
    "The Wiltern": "The Wiltern, Los Angeles, CA, USA",
    "Headlights on the 101": "US 101, Hollywood, Los Angeles, CA, USA",
    "Coyote Eyes": None,
    "Sodium Streetlights": None,
    "Metro K Line": "Metro K Line, Los Angeles, CA, USA",
    "Griffith Observatory": "Griffith Observatory, Los Angeles, CA, USA",
    "Bacon-Wrapped Hot Dogs": None,
    "Little Tokyo Lanterns": "Little Tokyo, Los Angeles, CA, USA",
    "Helicopter Spotlight": None,
    "Palm Silhouettes": None,
    "Last Light Over San Pedro": "San Pedro, Los Angeles, CA, USA",
    "In-N-Out Neon": None,
    "Marine Layer": None,
    "Dodger Blue": "Dodger Stadium, Los Angeles, CA, USA",
    "City Hall": "Los Angeles City Hall, 200 N Spring St, Los Angeles, CA, USA",
    "Sixth Street Bridge": "Sixth Street Viaduct, Los Angeles, CA, USA",
    "Lakers Purple": "Crypto.com Arena, Los Angeles, CA, USA",
    "LAX Pylons": "Los Angeles International Airport, Los Angeles, CA, USA",
    "Koreatown Neon": "Koreatown, Los Angeles, CA, USA",
    "Port of LA": "Port of Los Angeles, San Pedro, CA, USA",
    "Elysian Park": "Elysian Park, Los Angeles, CA, USA",
    "Downtown Skyline": "Downtown Los Angeles, CA, USA",
    "Mariachi Plaza": "Mariachi Plaza, Los Angeles, CA, USA",
    "Al Pastor Trompo": None,
    # Planned palette changes
    "Backyard Swimming Pool": None,
    "Little Ethiopia Coffee": "Little Ethiopia, Los Angeles, CA, USA",
    "Chinatown Central Plaza": "Chinatown Central Plaza, Los Angeles, CA, USA",
    "Pasadena Rose Float": "Pasadena, CA, USA",
    "Ube Ice Cream": None,
    "Thai Tea": None,
    "Catalina at Dusk": "Santa Catalina Island, CA, USA",
    "Long Beach Queen Mary": "Queen Mary, Long Beach, CA, USA",
}


class GeocodeError(Exception):
    pass


def variable(name):
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "--" + re.sub("[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def normalize(name):
    return name.strip().replace("'", "’")


LOOKUP = {normalize(name): query for name, query in QUERIES.items()}


def get_api_key():
    key = os.environ.get("GOOGLE_GEOCODER", "").strip()
    if key:
        return key
    zshrc = Path.home() / ".zshrc"
    if zshrc.exists():
        try:
            result = subprocess.run(
                ["zsh", "-ic", 'printf "\\0%s\\0" "$GOOGLE_GEOCODER"'],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=10,
            )
            parts = result.stdout.split("\0")
            if len(parts) >= 3 and parts[-2].strip():
                return parts[-2].strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
    raise GeocodeError("GOOGLE_GEOCODER is not set in the environment or ~/.zshrc.")


def geocode(query, key):
    params = urlencode(
        {
            "address": query,
            "bounds": f"{SOUTH},{WEST}|{NORTH},{EAST}",
            "components": "country:US|administrative_area:CA",
            "region": "us",
            "language": "en",
            "key": key,
        }
    )
    url = f"{ENDPOINT}?{params}"
    error = ""
    for attempt in range(3):
        if attempt:
            time.sleep(2 ** (attempt - 1))
        try:
            with urlopen(url, timeout=20) as response:
                data = json.load(response)
        except HTTPError as exc:
            error = f"HTTP {exc.code}"
            if exc.code == 429 or exc.code >= 500:
                continue
            raise GeocodeError(f"{query}: {error}") from None
        except (URLError, TimeoutError, OSError):
            error = "network error"
            continue
        except (ValueError, UnicodeError):
            raise GeocodeError(f"{query}: invalid response from Google") from None

        status = data.get("status")
        if status == "ZERO_RESULTS":
            return None, "not_found"
        if status in ("UNKNOWN_ERROR", "OVER_QUERY_LIMIT"):
            error = status
            continue
        if status != "OK":
            message = str(data.get("error_message", "")).replace(key, "[redacted]")
            raise GeocodeError(f"{query}: {status} {message}".strip())

        for result in data.get("results", []):
            location = result["geometry"]["location"]
            lat, lon = location["lat"], location["lng"]
            if not (SOUTH <= lat <= NORTH and WEST <= lon <= EAST):
                continue
            types = set(result.get("types", []))
            address = result.get("formatted_address", "")
            # Reject fallback results for the whole city, county, state or country.
            if address in ("Los Angeles, CA, USA", "California, USA", "United States"):
                continue
            if types & {"country", "administrative_area_level_1", "administrative_area_level_2"}:
                continue
            return result, "ok"
        return None, "no_local_match"
    raise GeocodeError(f"{query}: {error}")


def save(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as file:
            temp = Path(file.name)
            json.dump(entries, file, indent=2, ensure_ascii=False)
            file.write("\n")
        temp.chmod(0o644)
        temp.replace(path)
    finally:
        if temp and temp.exists():
            temp.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, default=INPUT, help="input CSV (default: studio/colors.csv)")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="output JSON (default: output/locations.json)")
    parser.add_argument("--refresh", action="store_true", help="request all locations again instead of reusing saved results")
    args = parser.parse_args()

    if args.input.resolve() == args.output.resolve():
        parser.error("input and output must be different files")

    with args.input.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    cache = {}
    if args.output.exists() and not args.refresh:
        for entry in json.loads(args.output.read_text(encoding="utf-8")):
            if entry.get("status") == "ok" and entry.get("query"):
                cache[entry["query"]] = {
                    field: entry.get(field)
                    for field in ("lat", "lon", "formatted_address", "place_id", "location_type", "partial_match", "status")
                }

    key = None
    entries = []
    requests = 0
    for row in rows:
        name = row["name"]
        normalized = normalize(name)
        if normalized in LOOKUP:
            query = LOOKUP[normalized]
        else:
            query = f"{name}, Los Angeles, CA, USA"
            print(f"No mapping for {name}; trying {query}. Add it to QUERIES to customize or skip it.", file=sys.stderr)

        result = {
            "lat": None,
            "lon": None,
            "formatted_address": None,
            "place_id": None,
            "location_type": None,
            "partial_match": False,
            "status": "skipped",
        }
        if query:
            if query not in cache:
                if key is None:
                    key = get_api_key()
                if requests:
                    time.sleep(0.1)
                requests += 1
                match, status = geocode(query, key)
                if match:
                    geometry = match["geometry"]
                    result.update(
                        lat=geometry["location"]["lat"],
                        lon=geometry["location"]["lng"],
                        formatted_address=match.get("formatted_address"),
                        place_id=match.get("place_id"),
                        location_type=geometry.get("location_type"),
                        partial_match=bool(match.get("partial_match", False)),
                        status=status,
                    )
                else:
                    result["status"] = status
                cache[query] = result
            result = cache[query]

        entries.append(
            {
                "name": name,
                "variable": variable(name),
                "palette": row["palette"],
                "query": query,
                **result,
            }
        )
        print(f"{name}: {result['status']} — {result['formatted_address'] or ''} ({result['lat']}, {result['lon']})")

    save(args.output, entries)
    counts = {}
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    summary = ", ".join(f"{count} {status}" for status, count in counts.items())
    print(f"Wrote {len(entries)} entries to {args.output} ({summary}; {requests} queries).")


if __name__ == "__main__":
    try:
        main()
    except (GeocodeError, OSError, ValueError, KeyError) as exc:
        sys.exit(f"Error: {exc}")
