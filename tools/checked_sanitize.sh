#!/bin/sh
# Rebuild compiler, runtime, and generated programs with the same diagnostics.
set -eu
repo=$(pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-sanitized.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$tmp/kit"
cp -R compiler runtime stdlib tests examples "$tmp/kit/"
cp packaging/Makefile "$tmp/kit/"
cd "$tmp/kit"
cat > cc-with-checks <<'CC'
#!/bin/sh
exec "${HOST_CC:-cc}" -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer "$@"
CC
chmod +x cc-with-checks
export HOST_CC="${CC:-cc}"
export CC="$PWD/cc-with-checks"
# ASan reserves shadow memory. Its RSS is not comparable to uninstrumented RSS.
make -s -j1 kit CFLAGS='-std=c11 -O1 -Wall -Wextra -Werror'
make -s -j1 build/test-lru42 build/test-regex42 CFLAGS='-std=c11 -O1 -Wall -Wextra -Werror'
./build/test-lru42
./build/test-regex42
for t in lang42 text42 programs calculator semantics recurrences typed_rank emit4 emit41 incremental41 v4_language api_library api_numbers api_data api_text; do
    python3 -B "tests/$t.py" "$PWD/build/goodboy"
done
python3 -B - <<'PY'
import sys
sys.path.insert(0, 'tests')
import regions
regions.memory = lambda app: None
regions.main()
PY
cd "$repo"
