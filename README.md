# Google Maps Datenextraktion – PoC

Kompaktes Tool zur automatischen Extraktion von Kontaktdaten aus Google Maps.  
**PoC-Fokus:** Thai Massage / Thai Masszázs in Ungarn.

## Funktionsweise

1. Erstellt ein Raster von Suchpunkten über die Zielregion (Default: Ungarn)
2. Sucht für jedes Keyword an jedem Punkt via Google Places API
3. Dedupliziert Ergebnisse anhand der `place_id`
4. Holt Detail-Informationen (Telefon, Website, etc.) für jeden Treffer
5. Speichert alles als CSV

## Setup

```bash
# 1. Dependencies installieren
pip install -r requirements.txt

# 2. API Key setzen (Google Cloud Console → APIs & Services → Credentials)
#    Benötigte API: "Places API" aktivieren
export GOOGLE_MAPS_API_KEY="AIza..."
```

## Usage

```bash
# Standard-PoC: Thai Massage in Ungarn
python gmaps_extractor.py

# Eigene Keywords
python gmaps_extractor.py --keywords "Friseur" "Barber Shop"

# Andere Region (Bounding Box als lat/lng)
python gmaps_extractor.py --south 47.27 --north 47.60 --west 18.92 --east 19.17

# Output-Datei angeben
python gmaps_extractor.py -o thai_massage_ungarn.csv

# Ergebnisse auf Ungarisch
python gmaps_extractor.py --lang hu

# Suchradius anpassen (Default: 50 km)
python gmaps_extractor.py --radius 30
```

## Ausgabe (CSV)

| Feld                | Beschreibung                    |
|---------------------|---------------------------------|
| `name`              | Firmenname                      |
| `address`           | Vollständige Adresse            |
| `phone`             | Lokale Telefonnummer            |
| `international_phone` | Internationale Telefonnummer  |
| `website`           | Website-URL                     |
| `email`             | E-Mail (falls verfügbar)        |
| `rating`            | Google-Bewertung (1-5)          |
| `total_ratings`     | Anzahl Bewertungen              |
| `lat` / `lng`       | Koordinaten                     |
| `place_id`          | Google Place ID                 |
| `google_maps_url`   | Direkter Google Maps Link       |
| `types`             | Kategorien                      |
| `business_status`   | Status (OPERATIONAL, etc.)      |
| `keyword_found_by`  | Suchbegriff, der den Treffer fand |

## Kosten-Schätzung (PoC Ungarn)

- ~40 Grid-Punkte × 2 Keywords = ~80 Text-Search-Aufrufe
- Pro gefundenem Eintrag: 1 Place-Details-Aufruf
- Geschätzte Kosten: $5–15 je nach Trefferzahl
- Google bietet $200/Monat Gratis-Guthaben für neue Projekte

## API Key erstellen

1. [Google Cloud Console](https://console.cloud.google.com/) öffnen
2. Neues Projekt erstellen (oder bestehendes wählen)
3. **APIs & Services → Library** → "Places API" suchen und aktivieren
4. **APIs & Services → Credentials** → "Create Credentials" → "API Key"
5. Key kopieren und als `GOOGLE_MAPS_API_KEY` setzen
