#!/bin/sh
# Run on Linux ARM64 with the installed 0.3 kit, a fighter directory, the
# upstream clock binary, an arena result and a new output directory.
set -eu
test "$#" -eq 5 || { echo "usage: $0 KIT FIGHTER CLOCK ARENA_JSON NEW_DIR" >&2; exit 2; }
kit=$(realpath "$1")
project=$(realpath "$2")
clock=$(realpath "$3")
numbers=$(realpath "$4")
scripts=$(dirname "$(realpath "$0")")
sizes=$(realpath "$scripts/../tests/sizes.txt")
mkdir "$5"
out=$(realpath "$5")
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
cd "$work"
mkdir tests
grep '^sort ' "$sizes" > tests/sizes.txt
"$kit/goodboy" emit "$project"/jobs/*.boy >module.c
"$kit/goodboy" release normal "$project"/jobs/*.boy
"$kit/bin/xzdec" "$kit/opt.tar.xz" | tar xf -
build() {
    app=$1
    shift
    (
        export LD_LIBRARY_PATH="$work/opt/deps"
        opt/bin/cc1 -quiet -Werror -std=c11 -O3 -nostdinc -I"$kit/sys" -I"$kit/include" \
            -march=armv8-a+crypto -mtune=neoverse-n2 -ffp-contract=off -fno-math-errno \
            -ffunction-sections -fdata-sections "$@" module.c -o module.s
        opt/bin/as module.s -o module.o
        opt/bin/ld -static -s --gc-sections -z noexecstack -z max-page-size=4096 \
            "$kit"/crt/crt1.o "$kit"/crt/crti.o module.o "$kit"/lib/*.o \
            --start-group opt/libc.a opt/libgcc.a --end-group "$kit"/crt/crtn.o -o "$app"
    )
    "./$app" --test "$project"/tests/*.boy
}
build serial -DGOODBOY_DISABLE_PROVEN_RANK -DGOODBOY_DISABLE_FOLD
build bounds -DGOODBOY_DISABLE_AFFINE -DGOODBOY_DISABLE_FOLD
build affine -DGOODBOY_DISABLE_FOLD
build fold -DGOODBOY_DISABLE_AFFINE
build both
cmp normal both
sha256sum normal serial bounds affine fold both
python3 -B "$scripts/duel.py" "$clock" "$numbers" ./serial ./bounds ./affine ./fold ./both \
    --seconds 0.15 --rounds 8 --out "$out/sort.json"
