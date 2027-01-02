#!/bin/sh
# Compare the same rules with different boundaries around a planning call.
set -eu
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-pickup.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
build/goodboy controller "$d/deliver" tests/quay43/pickup.boy
printf 'dock\ngate\ngate\ndock\ngate\ndock\ndock\n' > "$d/answers"
# Construct the expected dialogue directly from the replies.
head -n 6 "$d/answers" | awk '{print "ask where"; print "do " $0} END {print "done"}' > "$d/six"
"$d/deliver" 6 < "$d/answers" > "$d/together"
cmp "$d/six" "$d/together"
status=0
"$d/deliver" 7 < "$d/answers" > "$d/never" 2> "$d/error" || status=$?
test "$status" = 2
test ! -s "$d/never"
grep -q '1\.\.64 worlds' "$d/error"
while IFS= read -r answer; do
    printf '%s\n' "$answer" | "$d/deliver" 1
done < "$d/answers" > "$d/separate"
awk '{print "ask where"; print "do " $0; print "done"}' "$d/answers" | cmp - "$d/separate"
echo 'Pickup: six customers together passed, seven exceeded the scenario limit, seven local calls passed.'
