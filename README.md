# Google Maps Datenextraktion – PoC

Kompaktes Tool zur automatischen Extraktion von Kontaktdaten aus Google Maps.  
**PoC-Fokus:** Thai Massage / Thai Masszázs in Ungarn.

## Funktionsweise

1. Erstellt ein Raster von Suchpunkten über die Zielregion (Default: Ungarn)
2. Sucht für jedes Keyword an jedem Punkt via Google Places API
3. Dedupliziert Ergebnisse anhand der `place_id`
4. Holt Detail-Informationen (Telefon, Website, etc.) für jeden Treffer
5. Speichert alles als CSV

## Quick Setup (lokal)

```bash
pip install -r requirements.txt
export GOOGLE_MAPS_API_KEY="AIza..."
python3 gmaps_extractor.py
```

## VM-Deployment (Cloudzy / Ubuntu 24.04)

### Schritt 1: VM erstellen auf Cloudzy

1. Auf [cloudzy.com](https://cloudzy.com) einloggen
2. **New Server** → Location egal (EU empfohlen) → **Ubuntu 24.04**
3. Kleinste Instanz reicht (1 vCPU, 1 GB RAM)
4. Server erstellen → IP-Adresse und Root-Passwort notieren

### Schritt 2: Per SSH verbinden

```bash
ssh root@<DEINE-VM-IP>
```

Beim ersten Login Passwort eingeben (aus Cloudzy Dashboard).

### Schritt 3: Automatisches Setup (ein Befehl)

```bash
curl -sL https://raw.githubusercontent.com/poncho7777/kaltakquise_bot/main/setup.sh | bash
```

Oder manuell:

```bash
apt update && apt install -y python3 python3-pip python3-venv git
git clone https://github.com/poncho7777/kaltakquise_bot.git ~/gmaps-extractor
cd ~/gmaps-extractor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Schritt 4: API Key setzen

```bash
cd ~/gmaps-extractor
echo 'GOOGLE_MAPS_API_KEY=AIza...' > .env
chmod 600 .env
```

Das Script lädt `.env` automatisch – kein `source` oder `export` nötig.

### Schritt 5: Extractor starten

```bash
cd ~/gmaps-extractor
source .venv/bin/activate
python3 gmaps_extractor.py
```

Im Hintergrund laufen lassen (SSH-Verbindung kann geschlossen werden):

```bash
nohup python3 gmaps_extractor.py > log.txt 2>&1 &
# Fortschritt prüfen:
tail -f log.txt
```

### Schritt 6: CSV herunterladen

Vom eigenen Rechner aus:

```bash
scp root@<VM-IP>:~/gmaps-extractor/ergebnisse_*.csv .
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
