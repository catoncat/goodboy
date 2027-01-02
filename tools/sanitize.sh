#!/bin/sh
# Compile BOTH the lowered module and the full runtime with instrumentation.
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-check.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
instrument() {
    name=$1
    shift
    build/goodboy emit "$@" > "$tmp/$name.c"
    "${CC:-cc}" -std=c11 -Istdlib -Iruntime -O1 -Werror -ffp-contract=off \
        -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer \
        "$tmp/$name.c" runtime/order.c stdlib/*.c -lm -o "$tmp/$name"
}
instrument arena fighters/goodboy/jobs/*.boy
"$tmp/arena" --test fighters/goodboy/tests/*.boy
set --
for file in fighters/goodboy/jobs/*.boy; do
    replacement="fighters/goodboy/changes/${file##*/}"
    if [ -f "$replacement" ]; then file=$replacement; fi
    set -- "$@" "$file"
done
instrument changed "$@"
if [ -n "${UPSTREAM:-}" ]; then
    python3 tools/holdout.py "$UPSTREAM" "$tmp/arena" "$tmp/changed"
fi
python3 - "$tmp" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'tools')
import check
for name, data in [('arena','tiny'), ('changed','changes')]:
    check.verify(Path(sys.argv[1])/name, Path('tests',data+'.txt').read_text().splitlines())
PY
