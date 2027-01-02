#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -c SHA256SUMS
else
    shasum -a 256 -c SHA256SUMS
fi
compiler=${GOODBOY:-$(cd ../../.. && pwd -P)/build/goodboy}
tmp=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-apps.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
for name in first second; do
    "$compiler" release "$tmp/$name" "$PWD/$name.boy"
    "$tmp/$name" < "cases/$name.in" > "$tmp/$name.out"
    diff -u "cases/$name.out" "$tmp/$name.out"
done
"$tmp/second" --ms < cases/second.in > "$tmp/ms.out"
diff -u cases/second.ms.out "$tmp/ms.out"
python3 -B - "$tmp" <<'PY'
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])

def run(name, data, *args, status=0):
    p = subprocess.run([str(root / name), *map(str, args)], input=data,
                       stdout=subprocess.PIPE, timeout=15)
    if p.returncode != status:
        raise SystemExit(f"{name} {args} exited {p.returncode}, wanted {status}")
    return p.stdout

def expect(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label} mismatch: {actual[:180]!r} != {expected[:180]!r}")

# Independent, hand-computed examples in input order. No answer files are emitted.
checks = {
    "first": (b"-5\n3\n6\n-2", [-3, 5, 5, 8, 8, -2], [2, 0, 6, 10, 8, 4]),
    "second": (b"-5\n2\n3\n3", [-2, -7, 5, 29, -10, 2], [3, 0, 3, 18, 9, 0]),
}
domain = range(-28, 29)
stream = "".join(f"{x}\n{y}\n" for x in domain for y in domain).encode()
for name, (sample, a, b) in checks.items():
    count = int(Path(name + ".count").read_text())
    if count != len(a) or count != len(b) or count < 6:
        raise SystemExit(f"count mismatch in {name}")
    for i in range(1, count + 1):
        expect(run(name, sample, i), f"{a[i-1]}\n{b[i-1]}\n".encode(), (name, i))
        data = run(name, stream, i)
        if data.count(b"\n") != len(domain)**2 or not data.endswith(b"\n") or any(
            re.fullmatch(rb"-?[0-9]+", line) is None for line in data[:-1].split(b"\n")
        ):
            raise SystemExit(f"{name} {i} output format or count mismatch")
    expect(run(name, b"", 1), b"", name)
    run(name, b"1\n", 1, status=2)
    run(name, b"", 0, status=2)
    run(name, b"", count + 1, status=2)
    print(f"{name}: fresh build, sample and {count} x {len(domain)**2} input pairs OK")

expect(run("first", b"4 0\nA B 4 -4\nC D 0 1\n"),
       b"RUN A>B loads=0,4,0 cross=4 stock=0\n"
       b"RUN C>D loads=0,0,1 cross=0 stock=1\n"
       b"TOTAL runs=2 held=0 moves=9 bike_legs=5 stock=1\n", "capacity")
expect(run("second", b"0,0\n" * 4096 + b"-32768,32767"),
       b"start=0 frames=4096 peak=0 at=0 mid=0 side=0 loss=0 similarity=silent\n"
       b"start=4096 frames=1 peak=32768 at=4096 mid=1 side=65535 loss=32767 similarity=-999\n",
       "block reset")
expect(run("second", b"-32768,-32768\n" * 4096),
       b"start=0 frames=4096 peak=32768 at=0 mid=32768 side=0 loss=0 similarity=1000\n",
       "full scale")
run("second", b"32768,0\n", status=2)
print("Business boundary cases OK")
PY
