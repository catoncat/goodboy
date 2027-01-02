#!/bin/sh
# Replay a prefix in a separately compiled program. The old binary stays usable.
set -eu
d=tests/world/replay
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-replay.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
compile() { build/goodboy release "$tmp/$1" "$2" "$d/host.boy"; }
compile old "$d/first.boy"
compile new "$d/revised.boy"
"$tmp/old" pause > "$tmp/receipt"
"$tmp/new" pause > "$tmp/rebuilt"
cmp "$tmp/receipt" "$tmp/rebuilt"
reject_replay() {
    rc=0
    "$tmp/$1" "$2" < "$tmp/receipt" > "$tmp/out" 2> "$tmp/err" || rc=$?
    test "$rc" = 2 && test ! -s "$tmp/out" && grep -q "$3" "$tmp/err" || {
        cat "$tmp/out" "$tmp/err" >&2
        exit 1
    }
}
reject_replay new pin 'no open branches'
reject_replay new forget 'unpruned owner'
reject_replay new relearn 'divergent replay'
# The same balances conceal a different wake time, layout or historical write.
for edit in 's/after 2u/after 3u/' 's/shared sent/private sent/' 's/selected\[self\] = ticket\[target\];/selected[self] = ticket[target]; sent[self] = 0u;/'; do
    sed "$edit" "$d/revised.boy" > "$tmp/edit.boy"
    compile bad "$tmp/edit.boy"
    reject_replay bad continue 'divergent replay'
done
mask=0
while test "$mask" -lt 16; do
    { cat "$tmp/receipt"; echo "$mask"; } > "$tmp/input"
    "$tmp/old" continue < "$tmp/input" > "$tmp/before"
    "$tmp/new" continue < "$tmp/input" > "$tmp/after"
    i=0
    while test "$i" -lt 4; do
        echo "1 $((i+1+100*((mask>>i)&1)))"
        i=$((i+1))
    done > "$tmp/expected"
    cmp "$tmp/before" "$tmp/expected"
    # At tick four only ticket four remains in date.
    printf '2 0\n2 0\n2 0\n' > "$tmp/expected"
    if test "$mask" -lt 8; then echo '1 4'; else echo '2 0'; fi >> "$tmp/expected"
    cmp "$tmp/after" "$tmp/expected"
    mask=$((mask+1))
done
echo 'ok  replay across two builds, 16 continuations, six rejected handoffs'
