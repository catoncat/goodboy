#!/bin/sh
# Local magnitude check in the isolated Debian guest. Docker layer accounting
# is unavailable here. Include the kit, sources, fresh development build and
# test executable (if separate). The release is measured on its own.
set -eu
size() {
    find "$@" \( -type f -o -type l \) -printf '%D-%i %s\n' |
        awk '!seen[$1]++ {total+=$2} END {print total}'
}
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
cd "$work"
for version in 5 6 7; do
    old=/src$version
    mkdir -p "tas$version/build/dev"
    cd "tas$version"
    cp -R "$old/jobs" "$old/tests" "$old/main.tas" .
    ln -s /usr/local/lib/tas/tas tas-link
    "/t$version/tas" build --no-pe main.tas -o build/dev/arena
    "/t$version/tas" test tests/all_test.tas -o build/dev/tests
    build/dev/tests >/dev/null
    echo "tas$version dev $(size /t$version .)"
    echo "tas$version app $(size build/dev/arena)"
    cmp build/dev/arena "/tas$version"
    cd ..
done
for tag in gb base; do
    mkdir "$tag"
    cd "$tag"
    if [ "$tag" = gb ]; then
        folder=/latest/fighters/goodboy
        kit=/final
    else
        folder=/arena/fighters/goodbase
        kit=/kit02
    fi
    cp -R "$folder/jobs" "$folder/tests" .
    "$kit/goodboy" build build/dev jobs/*.boy
    build/dev --test tests/*.boy
    echo "$tag dev $(size "$kit" .)"
    "$kit/goodboy" release build/release jobs/*.boy
    echo "$tag app $(size build/release)"
    if [ "$tag" = gb ]; then cmp build/release /finalapp; else cmp build/release /v02; fi
    cd ..
done
