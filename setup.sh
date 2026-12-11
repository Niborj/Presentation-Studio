#!/bin/zsh
# Cato Presentation Studio - one-time setup on macOS.
#   ./setup.sh            create .venv, install deps, install brand fonts for this user, build assets, self-test
#   ./setup.sh --no-fonts skip installing Archivo/Inter into ~/Library/Fonts
set -e
SK="${0:A:h}"
cd "$SK"
PY=${PYTHON:-python3}
echo "== Python virtualenv"
[ -d .venv ] || $PY -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
if ! .venv/bin/python -c "import cairosvg" 2>/dev/null; then
  echo "!! cairo library missing - install with: brew install cairo"; exit 1
fi
if [[ "$1" != "--no-fonts" ]]; then
  echo "== Brand fonts (Archivo, Inter - SIL OFL) -> ~/Library/Fonts"
  mkdir -p ~/Library/Fonts
  cp -n assets/fonts/archivo/*.ttf assets/fonts/inter/*.ttf ~/Library/Fonts/ 2>/dev/null || true
fi
echo "== Build brand base template and icon library from the official template"
( cd scripts && ../.venv/bin/python -m cps.brand.build_base && ../.venv/bin/python -m cps.brand.extract_icons >/dev/null )
if [ ! -f assets/plates/bokeh-hero.png ]; then
  echo "== Brand plates (light fields, depth-of-field rings, textures) - about a minute"
  ( cd scripts && ../.venv/bin/python -m cps.brand.plates >/dev/null )
fi

echo "== PowerPoint"
if [ -d "/Applications/Microsoft PowerPoint.app" ]; then
  echo "Microsoft PowerPoint found: PDF/PNG render, animation read-back and movie checks enabled."
  echo "First run may ask to allow Terminal/your agent to control PowerPoint (Automation) - allow it."
else
  echo "Microsoft PowerPoint not found: decks still build and pass structural QA; render/motion checks are skipped."
fi
echo "== Self-test"
( cd scripts && ../.venv/bin/python -m pytest -q ../tests )
echo "Done. Build a deck:  ./cps build examples/benchmark-a-executive/deck.yaml --out /tmp/deck"
