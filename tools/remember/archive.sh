#!/bin/sh
# Four protocol digests enter the seed through nested manifests. Restore their
# exact bytes in a disposable copy, keeping the current verifier and results.
set -eu
repository=${1:-.}
original=379a6ac1a14ce31a1151812affc41975b1de5af6
if ! git -C "$repository" cat-file -e "$original^{commit}" 2>/dev/null; then
    echo "Pass a path to a Goodboy clone containing $original." >&2
    exit 1
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-memory.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/tools" "$work/evidence"
cp -R tools/remember tools/raw42 tools/mag42 tools/goodboy-memory \
    tools/dispatch42.py tools/dispatch_parts42.py "$work/tools/"
cp -R evidence/memory "$work/evidence/"
for name in protocol revision laws branches; do
    path=evidence/memory/$name.md
    git -C "$repository" show "$original:$path" > "$work/$path"
done
(
    cd "$work"
    python3 -B tools/remember/replay.py
    python3 -B tools/remember/fresh.py report
)
