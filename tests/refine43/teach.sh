#!/bin/sh
# Raw transitions and proposed deletions contain no answers. The native
# teacher solves both sides. The native learner sees only the old tree,
# the keep mask and the verdict of the two executions.
set -eu
[ "$#" -eq 1 ] && [ ! -e "$1" ] && [ ! -L "$1" ] || { echo 'provide a new .law destination' >&2; exit 2; }
dest=$1
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-law.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
sh tools/refine43/build.sh --exact teach "$tmp/teacher" tests/practice43/random.boy
build/goodboy release "$tmp/learn" tests/refine43/law/law.boy
while IFS="$(printf '\t')" read -r worlds width ticks goal rules label masks; do
    # The fixture's final field consists only of space-delimited binary words.
    case $masks in *[!01\ ]*|'') exit 1;; esac
    printf '%s\n' $masks | "$tmp/teacher" "$worlds" "$width" "$ticks" "$goal" "$rules" "$label" >> "$tmp/rows"
done < tests/refine43/law/tables.tsv
"$tmp/learn" learn < "$tmp/rows" > "$tmp/report"
cat "$tmp/report"
code=$(awk '$1=="fit" && $3==1 {print $2}' "$tmp/report")
[ -n "$code" ] || { echo 'no unique traversal' >&2; exit 3; }
(set -C; printf '%s\n' "$code" > "$dest")
