#!/bin/sh
# Train on a new numeric course. No archived policy, labels or Python needed.
set -eu
set -f
export LC_ALL=C
root=$(cd "$(dirname "$0")/../.." && pwd)
usage() {
  echo 'usage: lab.sh learn NEW_DIR < lessons | lab.sh solve DIR [keep|forget|first|second|plain] [LIMIT] < tasks | lab.sh challenge DIR [policy] < tasks' >&2
  exit 2
}
[ "$#" -ge 2 ] || usage
case "$2" in /*) d=$2;; *) d=$PWD/$2;; esac
case "$1" in
learn)
  [ "$#" = 2 ] || usage
  [ -x "$root/build/goodboy" ] || { echo 'Run make -s -j1 kit in the project root first.' >&2;exit 2; }
  mkdir "$d"
  w=$(mktemp -d "${TMPDIR:-/tmp}/gb-learn.XXXXXXXX")
  trap 'rm -r "$w"' EXIT
  trap 'exit 1' HUP INT TERM
  # Each line is a complete world. Require 16..128 nonblank rows.
  awk 'NF{print; n++} n>128 {exit 1} END{if(n<16) exit 1}' > "$w/course" || { echo 'Expected 16..128 lessons.' >&2;exit 2; }
  sh "$root/tests/invariant43/build.sh" "$root" "$d"
  "$d/model" learn < "$w/course" > "$d/memory.txt"
  set -- $(awk '$1=="gate" && $2==4 {print $3,$4,$5,$6}' "$d/memory.txt")
  echo "$*" > "$d/first"
  "$d/rebuild" study "$1" "$2" < "$w/course" > "$d/learned.txt"
  awk '$1=="policy" && $2==3 {print $3,$4,$5,$6}' "$d/learned.txt" > "$d/second"
  anchor=$(awk '$1=="baseline"{ print $2 }' "$d/learned.txt")
  printf '0 0 %s %s\n' "$anchor" "$anchor" > "$d/plain"
  arms=$(awk -v base="$anchor" 'function add(x){if(x!=base)print x}
       $1=="choose"{for(i=2;i<=5;i++) add($i)}
       $1=="gate" || $1=="policy"{add($5);add($6)}' "$d/memory.txt" "$d/learned.txt" | sort -nu)
  s=$root/tools/invariant43
  "$root/build/goodboy" release "$w/circle" "$root/tools/experience43/questions/queue.boy" "$s/edit.boy" "$s/order.boy" "$s/gate.boy" "$s/wire.boy" "$d/shared.boy" "$s/rebuild/forge.boy" "$s/session/circle.boy"
  for mode in keep forget; do
      "$w/circle" "$mode" 8 "$anchor" $arms < "$w/course" > "$d/$mode.txt"
      awk '$1=="round"{x=$(NF-4)" "$(NF-3)" "$(NF-2)" "$(NF-1)} END{print x}' "$d/$mode.txt" > "$d/$mode"
  done
  for mode in plain first second keep forget;do printf '%s ' "$mode"; cat "$d/$mode";done
  ;;
solve|challenge)
  mode=${3:-keep}
  case "$mode" in plain|first|second|keep|forget) ;; *) usage;;esac
  cmd=$1;limit=${4:-50000}
  read -r formula threshold left right < "$d/$mode"
  if [ "$cmd" = challenge ];then exec "$d/rebuild" attack "$formula" "$threshold";fi
  exec "$d/model" "$formula" "$threshold" "$left" "$right" "$limit"
  ;;
*) usage;;
esac
