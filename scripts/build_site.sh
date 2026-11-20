#!/usr/bin/env bash
# Build the browser (Pyodide) version of app.py into site/.
# Used locally and by .github/workflows/deploy.yml.
#
# Usage: scripts/build_site.sh [python]   (default python: .venv/bin/python)
set -euo pipefail

PY="${1:-.venv/bin/python}"
OUT=site

rm -rf "$OUT"
mkdir -p "$OUT"

# 1. Package model/ as a wheel. panel convert does not bundle local modules,
#    so the browser installs model/ from this wheel instead.
"$PY" -m pip wheel . --no-deps --quiet -w "$OUT"
rm -rf build groundwater_model.egg-info
WHEEL=$(cd "$OUT" && ls groundwater_model-*.whl)

# 2. Convert app.py. Listing requirements explicitly stops panel from trying
#    to install "model" from PyPI.
"$PY" -m panel convert app.py --to pyodide-worker --out "$OUT" \
    --requirements numpy matplotlib "./$WHEEL"

# 3. GitHub Pages serves index.html at the site root.
cp "$OUT/app.html" "$OUT/index.html"

# 4. Static files the page loads directly (the locator map from
#    scripts/make_locator_map.py).
cp -r assets "$OUT/assets"
echo "Built $OUT/ (serve with: $PY -m http.server -d $OUT 8000)"
