#!/bin/sh
# A single live month. The journal stays in this shell across program restarts.
# Only compile trusted .boy files. No external model or service is contacted.
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-quay.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
root=$(cd "$(dirname "$0")/.." && pwd)
g="$root/build/goodboy"
world="$root/examples/town.boy"
if [ ! -x "$g" ];then echo 'Build the kit first (make kit)' >&2;exit 1;fi
log=${1-ac.............................b.}
case "$log" in
    *[!abc.?]*|'') echo 'Need original day and borrowing events, not an account balance.' >&2;exit 2 ;;
esac
"$g" release "$tmp/town" "$world" "$root/examples/town_old.boy"
before=$(printf '%s?\n' "$log" | "$tmp/town")
printf 'Before closing\n%s\n' "$before"
echo 'Choose grace, scale, old, or enter a trusted .boy policy path.' >&2
IFS= read -r rule || exit 2
case "$rule" in
    old|grace|scale) rule="$root/examples/town_$rule.boy" ;;
    /*) ;;
    *) rule="$PWD/$rule" ;;
esac
"$g" release "$tmp/replacement" "$world" "$rule"
after=$(printf '%s?\n' "$log" | "$tmp/replacement")
if [ "$before" != "$after" ];then echo 'The replay changed earlier observations.' >&2;exit 2;fi
printf '%s!\n' "$log" | "$tmp/replacement"
echo 'Give one loaf to the shelter? Enter + or -.' >&2
IFS= read -r answer || exit 2
case "$answer" in +|-) ;; *) echo 'Expected + or -' >&2;exit 2;; esac
printf '%s!%s?\n' "$log" "$answer" | "$tmp/replacement" | tail -n 2
