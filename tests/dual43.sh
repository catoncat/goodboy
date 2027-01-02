#!/bin/sh
# Exercise the shipping driver and the emitted executables, from the project root.
set -eu
cd "$(dirname "$0")/.."
g=build/goodboy
d=$(mktemp -d "${TMPDIR:-/tmp}/dual-test.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM

"$g" plan "$d/direct.boy" examples/printshop.boy
"$g" plan "$d/query.boy" examples/printshop.boy -- 2
cmp "$d/direct.boy" tests/action43/outputs/print-0.boy
cmp "$d/query.boy" tests/action43/outputs/print-1.boy
test "$("$g" run "$d/direct.boy" </dev/null)" = "$(printf 'do universal-press\ndone')"
"$g" release "$d/press" "$d/query.boy"
"$g" controller "$d/shop" examples/printshop.boy
test "$("$d/shop" </dev/null)" = "$(printf 'do universal-press\ndone')"
rc=0
"$d/shop" 2 4 </dev/null > "$d/invalid" || rc=$?
test "$rc" -eq 3
test ! -s "$d/invalid"
# The question must reach the host before the host sends input.
python3 -B - "$d/press" "$d/shop" <<'PY'
import select, subprocess, sys
from itertools import product
for argv, answer in product(([sys.argv[1]], [sys.argv[2], '2']), ('wide', 'narrow', 'wrong')):
    p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert select.select([p.stdout], [], [], 3)[0], 'no prompt before reply'
        assert p.stdout.readline() == b'ask read-roll\n'
        out, _ = p.communicate((answer+'\n').encode(), timeout=3)
        if answer == 'wrong':
            assert (p.returncode, out) == (2, b'')
        else:
            assert (p.returncode, out) == (0, f'do {answer}-press\ndone\n'.encode())
    finally:
        if p.poll() is None:
            p.kill()
        p.wait()
PY
rc=0
"$g" plan "$d/impossible.boy" examples/printshop.boy -- 2 4 2>"$d/err" || rc=$?
test "$rc" -eq 3 && test ! -e "$d/impossible.boy" || exit 1
grep -q 'no guaranteed plan' "$d/err"
echo 'printshop: direct, interactive wide/narrow, unknown reply, impossible passed'

check_edits() {
    "$g" run "$1" > "$d/actual"
    "$g" run --history=batch "$1" > "$d/replay"
    cmp "$d/actual" "$d/replay"
    printf '%s\n' "$2" | tr ' ' '\n' > "$d/expected"
    diff -u "$d/expected" "$d/actual"
}
check_edits examples/edit_scan.boy '0 2 5 3 2'
check_edits examples/edit_energy.boy '29 85 4'
check_edits examples/edit_oscillator.boy '9 17 1525 2989 113 5 9'
check_edits tests/edits43/edit_tree.boy '7 201 228 297 892'
check_edits tests/edits43/edit_scan_wrap.boy '2 3 0 4294967295'
check_edits tests/edits43/edit_affine_position.boy '419 689 231'
for f in edit_scan_bad edit_affine_nonlinear; do
    rc=0
    "$g" check "tests/edits43/$f.boy" 2>"$d/err" || rc=$?
    test "$rc" -eq 1
    grep -q 'cannot prove a pure batch definition' "$d/err"
done
echo 'editable examples, wraparound, position, nonlinear and effect guards passed'
"${CC:-cc}" -std=c11 -O3 -Wall -Wextra -Werror -Istdlib -Iruntime tests/edits43/edit_tree.c stdlib/core.c -o "$d/tree"
"$d/tree"
for m in empty end max; do
    rc=0
    "$d/tree" "$m" 2>"$d/err" || rc=$?
    test "$rc" -eq 2
done
sh tests/edits43/semantics/check.sh
python3 -B tests/edits43/differential.py
python3 -B tests/edits43/algebra.py
sh tests/action43/smoke.sh
python3 -B tests/action43/check.py
for family in edits43 action43; do
    for i in 1 2 3; do
        echo "independent $family/$i"
        sh "tests/$family/independent/$i/check.sh"
    done
done
echo 'dual-test passed'
