#!/bin/sh
# Native ARM64 on Debian trixie. No fighter sources or project caches in the kit.
set -eu
test "$(uname -m)" = aarch64
dst=${1:-/opt/goodboy}
if [ -e "$dst" ]; then echo "use a fresh destination: $dst" >&2; exit 2; fi
opt="$dst/opt"
mkdir -p "$dst/bin" "$dst/dev" "$opt/bin" "$opt/deps" "$dst/crt" "$dst/sys" "$dst/include" "$dst/lib"
cp compiler/goodboy "$dst/goodboy"
mkdir -p "$dst/modules"
cp stdlib/dialogue.boy stdlib/splice.boy stdlib/screen.boy stdlib/mail.boy stdlib/notes.boy stdlib/promise.boy "$dst/modules/"
cp stdlib/barrier.boy "$dst/barrier.boy"
cp stdlib/seek.boy "$dst/seek.boy"
cat stdlib/world.boy stdlib/belief.boy stdlib/clock.boy > "$dst/world.boy"
cp compiler/action.boy compiler/experience.boy compiler/remember.boy "$dst/"
chmod +x "$dst/goodboy"
# The installed headers, driver, compiler and object producer form one ABI.
sdk=$({
    cat compiler/*.c compiler/*.h compiler/relations/*.[ch] stdlib/*.h runtime/*.h "$(cc -print-file-name=libtcc.a)"
    cat /usr/lib/aarch64-linux-musl/crt[1in].o /usr/lib/aarch64-linux-gnu/tcc/libtcc1.a
    find /usr/include/aarch64-linux-musl -type f -print0 | LC_ALL=C sort -z | xargs -0 cat
} | sha256sum | cut -c1-64)
cc -std=c11 -O2 -Wall -Wextra -Werror -s -DGOODBOY_NATIVE -DGOODBOY_SDK_ID="\"$sdk\"" \
    compiler/frontend.c compiler/native.c -ltcc -ldl -lm -o "$dst/goodboy-cc"
cc -std=c11 -O3 -Wall -Wextra -Werror -s compiler/relations/*.c -o "$dst/goodboy-relations"
cp compiler/series.py compiler/emitter.py compiler/apply.boy stdlib/methods/count.boy stdlib/methods/relation.boy "$dst/"
cc -std=c11 -O3 -s compiler/search.c -o "$dst/goodboy-search"
cp stdlib/*.h runtime/*.h "$dst/include/"
mkdir -p "$dst/wasi"
cp stdlib/*.c runtime/order.c "$dst/wasi/"
for src in stdlib/*.c runtime/order.c; do
    musl-gcc -std=c11 -O3 -Wall -Wextra -Werror -ffp-contract=off -fno-math-errno \
        -march=armv8-a+crypto -mtune=neoverse-n2 -ffunction-sections -fdata-sections \
        -fPIC -Istdlib -Iruntime -c "$src" -o "$dst/lib/$(basename "$src" .c).o"
done
musl-gcc -shared -s -Wl,-soname,libgoodboy.so -Wl,-Bsymbolic-functions "$dst"/lib/*.o -o "$dst/dev/libgoodboy.so"
cp -L /usr/lib/aarch64-linux-musl/libc.so /usr/lib/aarch64-linux-gnu/tcc/libtcc1.a "$dst/dev/"
cp -R /usr/include/aarch64-linux-musl/. "$dst/sys/"
cp /usr/lib/aarch64-linux-musl/crt[1in].o "$dst/crt/"
cp -L "$(gcc -print-prog-name=cc1)" "$opt/bin/cc1"
for name in as ld; do cp -L "$(command -v "$name")" "$opt/bin/$name"; done
for file in "$opt"/bin/*; do
    ldd "$file" | awk '$2 == "=>" && $3 ~ /^\// && $1 !~ /^(libc|libm|libz|libzstd|libgmp)\.so/ {print $3}' |
        while read -r path; do cp -L "$path" "$opt/deps/"; done
done
cp /usr/lib/aarch64-linux-musl/libc.a "$(gcc -print-libgcc-file-name)" "$opt/"
if [ "${GOODBOY_PACK:-1}" = 1 ]; then
    cp -L "$(command -v xzdec)" "$dst/bin/xzdec"
    tar --sort=name --mtime=@0 --owner=0 --group=0 -cf "$dst/opt.tar" -C "$dst" opt
    xz -T1 --arm64 --lzma2=preset=6 "$dst/opt.tar"
    rm -r "$opt"
fi
