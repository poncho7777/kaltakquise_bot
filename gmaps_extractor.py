#!/usr/bin/env python3
"""
Google Maps Datenextraktion – PoC
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Sucht automatisch nach Kategorien/Keywords in Google Maps für eine
bestimmte Region (Default: Ungarn) und extrahiert Kontaktdaten als CSV.

Usage:
    export GOOGLE_MAPS_API_KEY="your-key"
    python gmaps_extractor.py
    python gmaps_extractor.py --keywords "Friseur" "Barber" --output friseure.csv
    python gmaps_extractor.py --lang hu
"""

import argparse
import csv
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Auto-load .env file if present (so user doesn't need to `source .env`)
_env_file = Path(__file__).parent / ".env"
if _env_file.is_file():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip("'\""))

try:
    import googlemaps
except ImportError:
    sys.exit("googlemaps not installed. Run: pip install -r requirements.txt")


# ---------------------------------------------------------------------------
# Default configuration – Hungary / Thai Massage PoC
# ---------------------------------------------------------------------------
DEFAULT_KEYWORDS = ["Thai Massage", "Thai Masszázs"]
DEFAULT_OUTPUT = "ergebnisse_{timestamp}.csv"

# Hungary bounding box (approx.)
HUNGARY_BOUNDS = {
    "south": 45.74,
    "north": 48.58,
    "west": 16.11,
    "east": 22.90,
}

SEARCH_RADIUS_KM = 50  # radius per grid cell in km

CSV_FIELDS = [
    "name",
    "address",
    "phone",
    "international_phone",
    "website",
    "email",
    "rating",
    "total_ratings",
    "lat",
    "lng",
    "place_id",
    "google_maps_url",
    "types",
    "business_status",
    "keyword_found_by",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_grid(bounds: dict, radius_km: float) -> list[tuple[float, float]]:
    """
    Generate a grid of (lat, lng) centres that covers the bounding box.
    Grid spacing = radius * √2  (so adjacent circles overlap).
    """
    # 1° latitude ≈ 111 km everywhere
    lat_step = (radius_km * math.sqrt(2)) / 111.0
    # 1° longitude shrinks with latitude
    mid_lat = (bounds["south"] + bounds["north"]) / 2
    lng_step = (radius_km * math.sqrt(2)) / (111.0 * math.cos(math.radians(mid_lat)))

    grid = []
    lat = bounds["south"]
    while lat <= bounds["north"]:
        lng = bounds["west"]
        while lng <= bounds["east"]:
            grid.append((round(lat, 4), round(lng, 4)))
            lng += lng_step
        lat += lat_step
    return grid


def fetch_all_pages(client, **kwargs) -> list[dict]:
    """Run a Places text search and follow all next_page_token pages."""
    places = []
    resp = client.places(**kwargs)
    places.extend(resp.get("results", []))

    while resp.get("next_page_token"):
        time.sleep(2)  # Google requires a short delay before using the token
        resp = client.places(page_token=resp["next_page_token"], query=kwargs.get("query", ""))
        places.extend(resp.get("results", []))

    return places


DETAIL_FIELDS = [
    "name",
    "formatted_address",
    "formatted_phone_number",
    "international_phone_number",
    "website",
    "rating",
    "user_ratings_total",
    "geometry",
    "place_id",
    "url",
    "types",
    "business_status",
]


def get_place_details(client, place_id: str) -> dict:
    """Fetch detailed info for a single place."""
    try:
        resp = client.place(place_id, fields=DETAIL_FIELDS)
        return resp.get("result", {})
    except Exception as exc:
        print(f"    ⚠  Details-Fehler für {place_id}: {exc}")
        return {}


def detail_to_row(detail: dict, keyword: str) -> dict:
    """Convert a Place Details response into a flat CSV row."""
    geo = detail.get("geometry", {}).get("location", {})
    return {
        "name": detail.get("name", ""),
        "address": detail.get("formatted_address", ""),
        "phone": detail.get("formatted_phone_number", ""),
        "international_phone": detail.get("international_phone_number", ""),
        "website": detail.get("website", ""),
        "email": "",  # not available via Places API
        "rating": detail.get("rating", ""),
        "total_ratings": detail.get("user_ratings_total", ""),
        "lat": geo.get("lat", ""),
        "lng": geo.get("lng", ""),
        "place_id": detail.get("place_id", ""),
        "google_maps_url": detail.get("url", ""),
        "types": ", ".join(detail.get("types", [])),
        "business_status": detail.get("business_status", ""),
        "keyword_found_by": keyword,
    }


def write_csv(rows: list[dict], path: str) -> None:
    """Write rows to a CSV file (UTF-8 with BOM for Excel compatibility)."""
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Main extraction logic
# ---------------------------------------------------------------------------

def extract(
    api_key: str,
    keywords: list[str],
    bounds: dict,
    radius_km: float,
    language: str,
    output_path: str,
) -> None:
    client = googlemaps.Client(key=api_key)
    grid = build_grid(bounds, radius_km)
    radius_m = int(radius_km * 1000)

    print(f"Region-Grid: {len(grid)} Suchpunkte (Radius {radius_km} km)")
    print(f"Keywords:    {keywords}")
    print(f"Sprache:     {language}")
    print()

    seen_ids: set[str] = set()
    results: list[dict] = []
    api_calls = 0
    total_searches = len(keywords) * len(grid)
    search_num = 0

    for keyword in keywords:
        for lat, lng in grid:
            search_num += 1
            pct = search_num / total_searches * 100
            print(
                f"[{search_num}/{total_searches} {pct:5.1f}%] "
                f"'{keyword}' @ ({lat}, {lng})",
                end="",
            )

            try:
                places = fetch_all_pages(
                    client,
                    query=keyword,
                    location=(lat, lng),
                    radius=radius_m,
                    language=language,
                )
                api_calls += 1
            except googlemaps.exceptions.ApiError as exc:
                print(f"  API-Fehler: {exc}")
                time.sleep(2)
                continue
            except Exception as exc:
                print(f"  Fehler: {exc}")
                time.sleep(2)
                continue

            new_count = 0
            for place in places:
                pid = place.get("place_id")
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)

                detail = get_place_details(client, pid)
                api_calls += 1
                if detail:
                    results.append(detail_to_row(detail, keyword))
                    new_count += 1

                time.sleep(0.05)  # leichtes Rate-Limiting

            print(f"  → {len(places)} Treffer, {new_count} neu")

    # Write output
    write_csv(results, output_path)

    print()
    print("=" * 60)
    print(f"Fertig!  {len(results)} Einträge → {output_path}")
    print(f"API-Aufrufe: ~{api_calls}")
    print("=" * 60)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Google Maps Datenextraktion – PoC (Ungarn / Thai Massage)",
    )
    p.add_argument(
        "--api-key",
        default=os.environ.get("GOOGLE_MAPS_API_KEY", ""),
        help="Google Maps API Key (or set GOOGLE_MAPS_API_KEY env var)",
    )
    p.add_argument(
        "--keywords",
        nargs="+",
        default=DEFAULT_KEYWORDS,
        help=f"Suchbegriffe (Default: {DEFAULT_KEYWORDS})",
    )
    p.add_argument(
        "--output", "-o",
        default=DEFAULT_OUTPUT,
        help="Ausgabe-CSV-Datei (Default: ergebnisse_<timestamp>.csv)",
    )
    p.add_argument(
        "--radius",
        type=float,
        default=SEARCH_RADIUS_KM,
        help=f"Suchradius in km (Default: {SEARCH_RADIUS_KM})",
    )
    p.add_argument(
        "--lang",
        default="de",
        help="Sprache der Ergebnisse (Default: de)",
    )
    p.add_argument(
        "--south", type=float, default=HUNGARY_BOUNDS["south"],
        help="Südliche Grenze (Breitengrad)",
    )
    p.add_argument(
        "--north", type=float, default=HUNGARY_BOUNDS["north"],
        help="Nördliche Grenze (Breitengrad)",
    )
    p.add_argument(
        "--west", type=float, default=HUNGARY_BOUNDS["west"],
        help="Westliche Grenze (Längengrad)",
    )
    p.add_argument(
        "--east", type=float, default=HUNGARY_BOUNDS["east"],
        help="Östliche Grenze (Längengrad)",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()

    if not args.api_key:
        print("FEHLER: Google Maps API Key fehlt!")
        print()
        print("Setze den Key als Umgebungsvariable:")
        print("  export GOOGLE_MAPS_API_KEY='AIza...'")
        print()
        print("Oder übergib ihn als Argument:")
        print("  python gmaps_extractor.py --api-key 'AIza...'")
        print()
        print("API Key erstellen: https://console.cloud.google.com/apis/credentials")
        print("Benötigte APIs: Places API (aktivieren unter APIs & Services)")
        sys.exit(1)

    # Resolve output filename
    output = args.output
    if "{timestamp}" in output:
        output = output.replace("{timestamp}", datetime.now().strftime("%Y%m%d_%H%M%S"))

    bounds = {
        "south": args.south,
        "north": args.north,
        "west": args.west,
        "east": args.east,
    }

    extract(
        api_key=args.api_key,
        keywords=args.keywords,
        bounds=bounds,
        radius_km=args.radius,
        language=args.lang,
        output_path=output,
    )


if __name__ == "__main__":
    main()
