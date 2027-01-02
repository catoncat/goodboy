#!/bin/sh
set -eu
# Reconstruct overlays where the driver acquired new subcommands after freeze.
tmp=$(mktemp -d)
trap 'rm -r "$tmp"' EXIT
for manifest in growth transfer/initial transfer/shipping transfer/repair;do
    case "$manifest" in
      growth) ver=pretransfer ;;
      transfer/initial) ver=transfer ;;
      transfer/shipping) ver=preband ;;
      transfer/repair) ver=prelearn ;;
    esac
    while read -r digest name;do
        src=evidence/native43/$ver/$name
        if [ "$ver" = transfer ];then src=evidence/native43/transfer/$(basename "$name");fi
        if [ ! -f "$src" ];then src=$name;fi
        printf '%s  %s\n' "$digest" "$src" >> "$tmp/files"
    done < "evidence/native43/$manifest.sha256"
done
shasum -a 256 -c "$tmp/files"
for r in round1 round2 round3;do shasum -a 256 -c "evidence/native43/field/$r/freeze.sha256"; done
cmp compiler/search.c evidence/native43/field/round2/c/solve.c
cmp compiler/guide.h evidence/native43/guide/trim.h
sh tests/native43/summarize.sh evidence/native43/observations | cmp - evidence/native43/summary.txt
build/goodboy dream <evidence/native43/dream/stream 2>"$tmp/learn" | cmp - evidence/native43/dream/policy
build/goodboy vocabulary grow evidence/native43/growth/memory/100/grow.db | cmp - evidence/native43/growth/library.boy
echo "Frozen sources and deterministic artifacts verified"
