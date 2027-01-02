"""Exhaustive box + boundary checks. Pass a goodboy executable; --strip for 0.4.3."""
import argparse
from itertools import product
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MAX = 2**32 - 1


def bike(minutes, credits):
    return 65 * min(8, max(0, (minutes + 14) // 15 - credits))


def label(aisle, bay, level):
    if aisle < 12 and bay < 32 and level < 8:
        return 256 * aisle + 8 * bay + level
    return 65535


def ink(small, medium, large):
    volume = (5 * (3 * small + 5 * medium + 8 * large)) & MAX
    return (volume + 249) // 250


def queue(tickets, agents):
    if tickets == 0:
        return 0
    return 1 + (tickets >= 4 * agents) + (tickets >= 8 * agents)


def crew(day, shift):
    if shift > 3:
        return 0
    return range(1, 10)[(4 * (day % (1 << 30)) + shift) % 9]


def museum(day, hour, people):
    if day not in range(7) or hour not in range(10, 18) or (day, hour) == (2, 17):
        return 0
    return (people * (14, 14, 14, 14, 14, 17, 17)[day]) & MAX


# The interior anchor keeps other axes meaningful when one coordinate escapes.
CASES = [
    ("bikeshare", (121, 8), (46, 1), bike),
    ("warehouse", (12, 32, 8), (3, 5, 2), label),
    ("printshop", (16, 16, 16), (1, 2, 3), ink),
    ("helpdesk", (97, 12), (44, 4), queue),
    ("roster", (35, 4), (7, 2), crew),
    ("museum", (7, 24, 13), (6, 12, 3), museum),
]


def points(dims, anchor):
    yield from product(*map(range, dims))
    for i, end in enumerate(dims):
        for v in (end, end + 1, 1 << 30, 1 << 31, MAX):
            for base in (anchor, (0,) * len(dims), tuple(n - 1 for n in dims)):
                yield base[:i] + (v,) + base[i+1:]
    yield dims
    yield (MAX,) * len(dims)


def check(gb, temp, strip, name, dims, anchor, oracle):
    src = HERE / (name + ".boy")
    body = src.read_text()
    bounds = ", ".join(f"{n}u" for n in dims)
    contract = f" over ({bounds})"
    if body.count("discover fn ") != 1 or body.count(contract) != 1:
        raise ValueError(f"{name}: contract differs from test dimensions")
    if strip:
        src = temp / src.name
        src.write_text(body.replace("discover fn ", "fn ").replace(contract, ""))

    rows = list(points(dims, anchor))
    args = [str(x) for row in rows for x in row]
    expected = [str(oracle(*row)) for row in rows]

    def compare(mode, command):
        actual = subprocess.check_output(command, text=True).splitlines()
        if len(actual) != len(rows):
            raise SystemExit(f"{name} {mode}: got {len(actual)} lines, expected {len(rows)}")
        for row, got, want in zip(rows, actual, expected):
            if got != want:
                raise SystemExit(f"{name} {mode} {row}: got {got!r}, expected {want}")

    compare("run", [gb, "run", src, "--", *args])
    exe = temp / name
    subprocess.run([gb, "release", exe, src], check=True)
    compare("release", [exe, *args])
    exe.unlink()
    print(f"PASS {name}: {len(rows)} inputs x run/release", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", type=Path)
    parser.add_argument("--strip", action="store_true", help="remove discovery syntax in temporary copies")
    opts = parser.parse_args()
    gb = opts.goodboy.resolve()
    if gb.is_dir():
        gb = gb / ("goodboy" if (gb / "goodboy").is_file() else "build/goodboy")
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as directory:
        temp = Path(directory)
        os.environ["TMPDIR"] = str(temp)
        for case in CASES:
            check(gb, temp, opts.strip, *case)


if __name__ == "__main__":
    main()
