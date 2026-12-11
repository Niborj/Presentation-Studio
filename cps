#!/bin/zsh
# CLI wrapper:  ./cps build SPEC --out DIR [--movie]   |  ./cps ingest FILES --out DIR  |  ./cps plan --mode keynote
#               ./cps readback DECK.pptx  |  ./cps library EXAMPLES_DIR OUT_DIR  |  ./cps docs  |  ./cps test
#               ./cps forms [archetype[:layout]] [--looks a,b] [--render]    check the plug-in layouts in every look
SK="${0:A:h}"
PY="$SK/.venv/bin/python"; [ -x "$PY" ] || PY=python3
cmd="$1"; shift
args=()
for a in "$@"; do
  # make path-like arguments absolute (the command runs from scripts/); leave options, words and numbers alone
  if [[ "$a" == -* || "$a" == /* || "$a" == <-> ]]; then args+=("$a")
  elif [[ -e "$a" || "$a" == */* || "$a" == *.* ]]; then args+=("${a:a}")
  else args+=("$a"); fi
done
cd "$SK/scripts"
case "$cmd" in
  build)    exec "$PY" -m cps.build "${args[@]}" ;;
  ingest)   exec "$PY" -m cps.ingest.extract "${args[@]}" ;;
  plan)     exec "$PY" -m cps.plan "${args[@]}" ;;
  readback) exec "$PY" -m cps.render.powerpoint readback "${args[@]}" ;;
  library)  exec "$PY" -m cps.analyse.library "${args[@]}" ;;
  docs)     exec "$PY" -m cps.docs ;;
  clean)    exec "$PY" -m cps.clean "${args[@]}" ;;
  history)  exec "$PY" -m cps.variety "${args[@]}" ;;
  forms)    exec "$PY" -m cps.formcheck "${args[@]}" ;;
  base)     exec "$PY" -m cps.brand.build_base ;;
  test)     exec "$PY" -m pytest -q ../tests "${args[@]}" ;;
  *) echo "usage: cps build|ingest|plan|readback|library|docs|clean|history|forms|base|test ..."; exit 2 ;;
esac
