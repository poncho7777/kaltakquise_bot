#!/usr/bin/env bash
# =============================================================
# Setup-Script fuer Google Maps Extractor auf Ubuntu 24.04
# Einmal ausfuehren, dann laeuft alles.
# =============================================================
set -euo pipefail

echo "============================================"
echo " Google Maps Extractor – VM Setup"
echo "============================================"
echo ""

# --- 1. System-Pakete -----------------------------------------------
echo "[1/4] System-Pakete aktualisieren..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-pip python3-venv git > /dev/null

# --- 2. Repo klonen (falls noetig) -----------------------------------
REPO_DIR="$HOME/gmaps-extractor"

if [ -d "$REPO_DIR" ]; then
    echo "[2/4] Repo existiert bereits in $REPO_DIR – pull..."
    cd "$REPO_DIR"
    git pull --ff-only || true
else
    echo "[2/4] Repo klonen..."
    git clone https://github.com/poncho7777/kaltakquise_bot.git "$REPO_DIR"
    cd "$REPO_DIR"
fi

# --- 3. Python venv + Dependencies ----------------------------------
echo "[3/4] Python Virtual Environment einrichten..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q

# --- 4. API Key konfigurieren ---------------------------------------
echo "[4/4] API Key Konfiguration..."
ENV_FILE="$REPO_DIR/.env"

if [ -f "$ENV_FILE" ] && grep -q "GOOGLE_MAPS_API_KEY" "$ENV_FILE"; then
    echo "  .env existiert bereits mit API Key."
else
    echo ""
    echo "  -----------------------------------------------"
    echo "  Google Maps API Key wird benoetigt!"
    echo "  Erstellen unter: https://console.cloud.google.com/apis/credentials"
    echo "  Benoetigte API:  'Places API' aktivieren"
    echo "  -----------------------------------------------"
    echo ""
    read -rp "  API Key eingeben (oder Enter zum Ueberspringen): " API_KEY

    if [ -n "$API_KEY" ]; then
        echo "GOOGLE_MAPS_API_KEY=$API_KEY" > "$ENV_FILE"
        chmod 600 "$ENV_FILE"
        echo "  Key gespeichert in $ENV_FILE"
    else
        echo "  Uebersprungen. Spaeter manuell setzen:"
        echo "    echo 'GOOGLE_MAPS_API_KEY=AIza...' > $ENV_FILE"
    fi
fi

echo ""
echo "============================================"
echo " Setup abgeschlossen!"
echo "============================================"
echo ""
echo " Starten mit:"
echo "   cd $REPO_DIR"
echo "   source .venv/bin/activate"
echo "   source .env  # oder: export GOOGLE_MAPS_API_KEY='...'"
echo "   python3 gmaps_extractor.py"
echo ""
echo " CSV-Ergebnis herunterladen:"
echo "   scp user@<VM-IP>:$REPO_DIR/ergebnisse_*.csv ."
echo ""
