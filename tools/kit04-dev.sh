#!/bin/sh
# Create a private, incremental host kit while different library bindings
# are under development. Production builds use the normal Makefile.
set -eu
test "$#" -ge 1 || { echo "usage: $0 OUTPUT_DIR [numbers|data|text|library ...]" >&2; exit 2; }
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
mkdir -p "$1"
work=$(CDPATH= cd -- "$1" && pwd)
shift
test "$work" != "$root" && test "$work" != "$root/build"
cd "$root"
mkdir -p "$work"/include "$work"/lib "$work"/compiler
cp compiler/*.h compiler/frontend.c "$work/compiler/"
cp compiler/goodboy "$work/goodboy"
chmod +x "$work/goodboy"
cp stdlib/*.h runtime/*.h "$work/include/"
if [ "$#" -gt 0 ]; then
    for name in numbers data library text; do
        case " $* " in *" $name "*) continue;; esac
        : >"$work/compiler/bind_$name.h"
        : >"$work/include/bind_$name.h"
        if test -f "$work/lib/bind_$name.o"; then rm "$work/lib/bind_$name.o"; fi
    done
fi
flags="-std=c11 -O2 -Wall -Wextra -Werror -ffp-contract=off"
"${CC:-cc}" $flags "$work/compiler/frontend.c" -o "$work/goodboy-cc"
for src in stdlib/*.c runtime/order.c; do
    file=${src##*/}
    case "$file" in bind_*.c) if ! test -s "$work/include/${file%.c}.h"; then continue; fi;; esac
    cp "$src" "$work/$file"
    "${CC:-cc}" $flags -I"$work/include" -c "$work/$file" -o "$work/lib/${file%.c}.o"
done
"$work/goodboy" --version
