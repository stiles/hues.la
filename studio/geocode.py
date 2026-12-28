"""Geocode the locations in colors.csv with Google's Geocoding API.

Usage: python3 studio/geocode.py [--refresh]
Reads GOOGLE_GEOCODER from the environment or from .env in the repo root.
"""

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

if __package__:
    from .palette import CSV_PATH, read_colors
else:
    from palette import CSV_PATH, read_colors

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output/locations.json"
ENDPOINT = "https://maps.googleapis.com/maps/api/geocode/json"

# Southern California, including Catalina Island and Mount Baldy.
SOUTH, WEST, NORTH, EAST = 33.15, -119.10, 34.90, -117.40

# None marks colors without a specific location. Area names use a representative point.
QUERIES = {
    "101 Headlights": "US 101, Hollywood, Los Angeles, CA, USA",
    "405 Brake Lights": "Interstate 405, Los Angeles, CA, USA",
    "Angels Flight": "Angels Flight, Los Angeles, CA, USA",
    "Backyard Pool": None,
    "Baldwin Hills": "Baldwin Hills, Los Angeles, CA, USA",
    "Boyle Heights": "Boyle Heights, Los Angeles, CA, USA",
    "Bradbury Building": "Bradbury Building, 304 S Broadway, Los Angeles, CA, USA",
    "California Poppies": None,
    "Chinatown Plaza": "Chinatown Central Plaza, Los Angeles, CA, USA",
    "City Hall": "Los Angeles City Hall, 200 N Spring St, Los Angeles, CA, USA",
    "Coyote Eyes": None,
    "Crenshaw Boulevard": "Crenshaw Boulevard, Los Angeles, CA, USA",
    "Dockweiler Beach": "Dockweiler State Beach, Playa del Rey, CA, USA",
    "Dodger Stadium": "Dodger Stadium, Los Angeles, CA, USA",
    "Downtown Skyline": "Downtown Los Angeles, CA, USA",
    "East LA Mural": "East Los Angeles, CA, USA",
    "Echo Park Lake": "Echo Park Lake, Los Angeles, CA, USA",
    "Elysian Park": "Elysian Park, Los Angeles, CA, USA",
    "Freeway Signs": None,
    "Getty Center": "Getty Center, 1200 Getty Center Dr, Los Angeles, CA, USA",
    "Golden Hour": None,
    "Griffith Observatory": "Griffith Observatory, Los Angeles, CA, USA",
    "Griffith Park": "Griffith Park, Los Angeles, CA, USA",
    "Guava Paleta": "Mateo's Ice Cream & Fruit Bars, S Sepulveda Blvd, Culver City, CA, USA",
    "Hollywood Sign": "Hollywood Sign, Los Angeles, CA, USA",
    "In-N-Out Neon": None,
    "Jacaranda": None,
    "June Gloom": None,
    "Koreatown": "Koreatown, Los Angeles, CA, USA",
    # Google places "Los Angeles River" in Westchester. The bike path follows the river.
    "LA River": "Los Angeles River Bike Path, Los Angeles, CA, USA",
    "Lakers Purple": "Crypto.com Arena, Los Angeles, CA, USA",
    "LAPD Helicopter": None,
    "LAX Pylons": "Los Angeles International Airport, Los Angeles, CA, USA",
    "Leimert Park": "Leimert Park, Los Angeles, CA, USA",
    "Lifeguard Towers": None,
    "Little Ethiopia Coffee": "Little Ethiopia, Los Angeles, CA, USA",
    "Little Tokyo Lanterns": "Little Tokyo, Los Angeles, CA, USA",
    "MacArthur Park": "MacArthur Park, Los Angeles, CA, USA",
    "Metro K Line": "Metro K Line, Los Angeles, CA, USA",
    "Mexican Fan Palm": None,
    "Mooncake": "Monterey Park, CA, USA",
    "Mount Baldy": "Mount San Antonio, CA, USA",
    "Olvera Street": "Olvera Street, Los Angeles, CA, USA",
    "Paco’s Tacos": "Paco's Tacos, Los Angeles, CA, USA",
    "Palos Verdes": "Palos Verdes Peninsula, CA, USA",
    "Pasadena Rose Float": "Pasadena, CA, USA",
    "PCH": "Pacific Coast Highway, Santa Monica, CA, USA",
    "Pink Conchas": None,
    "Piñata District": "Piñata District, Los Angeles, CA, USA",
    "Port of LA": "Port of Los Angeles, San Pedro, CA, USA",
    "Queen Mary": "Queen Mary, Long Beach, CA, USA",
    "Randy’s Donuts": "Randy's Donuts, 805 W Manchester Blvd, Inglewood, CA, USA",
    "Salt Air": None,
    "San Gabriels": "San Gabriel Mountains, CA, USA",
    "San Pedro": "San Pedro, Los Angeles, CA, USA",
    "Santa Monica Pier": "Santa Monica Pier, Santa Monica, CA, USA",
    "Sawtelle": "Sawtelle, Los Angeles, CA, USA",
    "Sepulveda Pass": "Sepulveda Pass, Los Angeles, CA, USA",
    "Sixth Street Bridge": "Sixth Street Viaduct, Los Angeles, CA, USA",
    "Sodium Lights": None,
    # South Seas apartments in Reseda.
    "South Seas": "19223 Saticoy St, Reseda, CA 91335, USA",
    "Spanish Revival": None,
    "Sunset Boulevard": "Sunset Boulevard, Los Angeles, CA, USA",
    "Taco Truck": None,
    # Persian Square in Westwood.
    "Tehrangeles Saffron": "Westwood Blvd & Wilkins Ave, Los Angeles, CA, USA",
    "The 405": "Interstate 405, Los Angeles, CA, USA",
    "The Wiltern": "The Wiltern, 3790 Wilshire Blvd, Los Angeles, CA, USA",
    "Trompo al Pastor": None,
    "Ube Ice Cream": None,
    "Union Station": "Los Angeles Union Station, 800 N Alameda St, Los Angeles, CA, USA",
    "USS Iowa": "Battleship USS Iowa Museum, 250 S Harbor Blvd, San Pedro, CA, USA",
    "Valley Crape Myrtle": "San Fernando Valley, CA, USA",
    "Venice Beach": "Venice Beach, Ocean Front Walk, Venice, CA 90291, USA",
    "Vincent Thomas": "Vincent Thomas Bridge, San Pedro, CA, USA",
    "Watts Towers": "Watts Towers, Los Angeles, CA, USA",
}


class GeocodeError(Exception):
    pass


def normalize(name):
    return name.strip().replace("'", "’")


LOOKUP = {normalize(name): query for name, query in QUERIES.items()}


def _read_dotenv_key(env_path, name="GOOGLE_GEOCODER"):
    if not env_path.exists():
        return ""
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, sep, value = line.partition("=")
        if sep and key.strip() == name:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            return value.strip()
    return ""


def get_api_key(env_path=None):
    key = os.environ.get("GOOGLE_GEOCODER", "").strip()
    if key:
        return key
    key = _read_dotenv_key(env_path or (ROOT / ".env"))
    if key:
        return key
    raise GeocodeError("GOOGLE_GEOCODER is not set in the environment or .env.")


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
    parser.add_argument("--input", type=Path, default=CSV_PATH, help="input CSV (default: studio/colors.csv)")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="output JSON (default: output/locations.json)")
    parser.add_argument("--refresh", action="store_true", help="request all locations again instead of reusing saved results")
    args = parser.parse_args()

    if args.input.resolve() == args.output.resolve():
        parser.error("input and output must be different files")

    rows = read_colors(args.input)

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
                "variable": row["variable"],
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
