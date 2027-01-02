"""Run from the project root: python3 -B tests/edits43/differential.py [goodboy]."""
from itertools import combinations, zip_longest
from pathlib import Path
from random import Random
from subprocess import run
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
MASK = 2**32 - 1


def score(xs):
    # Enumerate positions in chronological order, including repeated values.
    pairs = sum((x + 3) * (y - 5) + x - y for x, y in combinations(xs, 2))
    triples = sum((x - y) * (z + 1) + x * z - y for x, y, z in combinations(xs, 3))
    product, peak, parity = 1, 0, 0
    for x in xs:
        product = product * (x - 1) & MASK
        peak = max(peak, (x * 3 + 7) & MASK)
        parity ^= (x * x + 5) & MASK
    return f"{pairs & MASK} {triples & MASK} {(product + peak - parity) & MASK}"


def trace():
    # Swap a pair, keep duplicate values, remove a zero factor, then pop past empty.
    yield from ["-", "+ 1", "+ 9", "= 0 9", "= 1 1", "+ 9", "= 1 0",
                "= 2 7", "-", "+ 7", "= 0 9", "-", "-", "-", "-"]
    rng = Random(43)
    # Cross several growth boundaries, edit both ends and the middle, then reuse space.
    for n in (33, 17, 8):
        for i in range(n):
            yield f"+ {rng.choice([0, 1, 2**31, MASK, rng.getrandbits(32)])}"
        for i in (0, n // 2, n - 1):
            yield f"= {i} {rng.getrandbits(32)}"
        for length in range(n, 0, -1):
            yield f"= {rng.randrange(length)} {rng.getrandbits(32)}"
            yield "-"


def states(ops):
    xs = []
    yield ()
    for line in ops:
        op, *args = line.split()
        if op == "+":
            xs.append(int(args[0]))
        elif op == "=":
            xs[int(args[0])] = int(args[1])
        elif op == "-":
            if xs:
                xs.pop()
        else:
            raise ValueError(line)
        yield tuple(xs)


# Each source has one invalid operation or observer. Check both modes independently.
WATCH = "watch w = total with edits; append w, 3u; "
INVALID = {
    "index type": WATCH + "replace w, 0, 1u;",
    "value type": WATCH + "replace w, 0u, 1;",
    "append type": WATCH + "append w, false;",
    "assignment": WATCH + "w = 1u;",
    "duplicate": WATCH + "watch w = total with edits;",
    "snapshot": WATCH + "let copy = w; replace copy, 0u, 2u;",
    "plain watch": "watch w = total; append w, 3u; replace w, 0u, 1u;",
    "producer": WATCH + "bytes b by i in 1u { replace w, i, 4u; yield 0u; }",
    "wrong argument": "watch w = scalar with edits;",
    "wrong result": "watch w = signed with edits;",
    "impure": "watch w = noisy with edits;",
}
DEFS = """
fn total(xs: [u32]) -> u32 { return sum x in xs { x }; }
fn scalar(x: u32) -> u32 { return x; }
fn signed(xs: [u32]) -> int { return 0; }
fn noisy(xs: [u32]) -> u32 { print("side effect"); return 0u; }
"""
BOUNDS = (["= 0 1"], ["+ 4", "= 1 7"], ["+ 4", "+ 8", "-", "= 1 9"],
          ["+ 3", f"= {MASK} 0"])
EFFECTS = ["a4", "b7", "i0", "v22", "r11", "40", "4294967292", "33", "11"]


def invoke(cmd, label, data="", reject=False):
    proc = run(cmd, input=data, text=True, capture_output=True, timeout=30)
    ok = 0 < proc.returncode < 126 if reject else proc.returncode == 0
    if not ok:
        raise SystemExit(f"{label}: expected {'failure' if reject else 'success'}, "
                         f"exit {proc.returncode}\n{proc.stderr[-1500:]}")
    return proc.stdout.splitlines()


def compare(label, got, want, ops):
    for i, (actual, expected) in enumerate(zip_longest(got, want)):
        if actual != expected:
            step = ops[i - 1] if 0 < i <= len(ops) else ""
            raise SystemExit(f"{label} at step {i} {step}: got {actual!r}, expected {expected!r}")


def main(goodboy):
    ops = list(trace())
    expected = [score(xs) for xs in states(ops)]
    with TemporaryDirectory(prefix="edits43-") as directory:
        bad = Path(directory) / "invalid.boy"
        for name, flags in (("default", []), ("batch", ["--history=batch"])):
            exe = Path(directory) / name
            invoke([goodboy, "build", exe, *flags, HERE / "edits.boy"], name)
            got = invoke([exe], name, "\n".join(ops) + "\n")
            compare(name, got, expected, ops)
            compare(name + " effects", invoke([exe, "effects"], name), EFFECTS, [])
            for lines in BOUNDS:
                label = f"{name} bounds {lines}"
                got = invoke([exe], label, "\n".join(lines) + "\n", reject=True)
                compare(label, got, map(score, states(lines[:-1])), lines)
            check = [goodboy, "check", *flags]
            bad.write_text(DEFS + "fn main() {" + WATCH + "replace w, 0u, 1u; }")
            invoke([*check, bad], name + " valid control")
            invoke([*check, HERE / "undo.boy"], name + " with undo", reject=True)
            for label, body in INVALID.items():
                bad.write_text(DEFS + "fn main() {" + body + "}")
                invoke([*check, bad], name + " " + label, reject=True)
    print(f"edits43: default and batch each passed {len(expected)} states, effects, "
          f"{len(BOUNDS)} bounds errors, {len(INVALID) + 1} rejections")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy")
