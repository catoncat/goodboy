#!/bin/sh
set -eu
here=${0%/*}
gb=build/goodboy
relation=stdlib/methods/relation.boy
oracle=tests/discovery/inquiry/oracle.boy

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-boxes.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

"$gb" build "$tmp/inverse" "$here/inverse.boy"
"$tmp/inverse" > "$tmp/lift.boy"
"$gb" release "$tmp/check" "$relation" "$tmp/lift.boy" "$here/search.boy" \
    "$here/cases.boy" "$oracle" "$here/check.boy"
"$tmp/check" > "$tmp/report"
diff -u - "$tmp/report" <<'EXPECTED'
set level attempts dfs boxes work transfers
dev 0 74386 793641 0 793641 0
dev 1 74386 793641 1030375 1824016 0
dev 2 37389 513626 731656 1245282 0
dev 3 33660 480135 758509 1238644 317
fresh[10] 0 165 750 0 750 0
fresh[10] 1 165 750 1336 2086 0
fresh[10] 2 148 690 1297 1987 0
fresh[10] 3 137 645 1472 2117 2
fresh 0 96534 877427 0 877427 0
fresh 1 96534 877427 1137378 2014805 0
fresh 2 45436 543714 760227 1303941 0
fresh 3 39097 493734 761965 1255699 436
EXPECTED
cat "$tmp/report"
