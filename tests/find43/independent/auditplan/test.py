#!/usr/bin/env python3
"""Usage: python3 test.py /absolute/path/to/goodboy. No cross-mode oracle."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MAX = 4294967295
DIV = "division by zero"
SHIFT = "shift count outside 0..31"
NONE = "first has no solution"


def cases():
    # 1. The very next candidate would divide by zero. At MAX, x+1 wraps
    # to zero and the *first* candidate traps. At 17 the bound excludes it.
    yield ("stop_at_success", (16,), 17,
           "k == a || 1u / (k - (a + 1u)) == 7u",
           [((x,), x) for x in range(17)] + [((17,), NONE), ((MAX,), DIV)], None)

    # 2. Moving the right disjunct first would manufacture a winner at 11.
    # At every other input, the left side is skipped by &&.
    yield ("trap_before_true", (38,), 13,
           "(a == 37u && 9u % (k ^ 11u) == 12u) || k == 11u || k == 12u",
           [], ("predicate traps", (37,), 11))

    # 3. Non-powers reach k=32. Both lazy guards matter at a=0.
    vals = list(range(34)) + [1 << 30, 1 << 31, MAX]
    yield ("nested_guards", (33,), 33,
           "(k < 32u && (1u << k) == a) || "
           "(k == 32u && (a == 0u || a % a == 0u))",
           [((x,), x.bit_length() - 1 if x and not (x & (x - 1)) else 32)
            for x in vals], None)

    # 4. Exactly 2^20 input-candidate pairs. Solve 5k = a - 5 mod 4096
    # using 5^-1=3277. A second interval can beat the isolated root.
    vals = list(range(256)) + [256, 4095, 4096, MAX - 1, MAX]
    yield ("disjoint_minima", (256,), 4096,
           "((k * 5u + 1u) & 4095u) == ((a + 4092u) & 4095u) || "
           "((a & 1u) == 1u && k >= 2048u)",
           [((x,), min(((x - 5) * 3277) % 4096, 2048 if x & 1 else 4095))
            for x in vals], None)

    # 5. Mixed radix enumerates 0..209 bijectively. Only the last point
    # would need the forbidden candidate 209. main never supplies that point.
    yield ("missing_corner", (2, 3, 5, 7), 209,
           "k == a + b * 2u + c * 6u + d * 30u",
           [], ("has no solution", (1, 2, 4, 6), None))

    # 6. The whole box has minimum zero. Cross each face separately.
    # Outside, 6 is reachable, 7 must fail, and high bits cannot be lost.
    rows = [((0, 0, 0, 0), 0), ((1, 3, 7, 15), 0),
            ((2, 0, 0, 0), 1), ((0, 4, 0, 0), 1), ((0, 0, 8, 0), 1),
            ((0, 0, 0, 16), 1), ((4, 16, 0, 0), 6), ((4, 16, 8, 0), NONE),
            ((0, 0, 0, 112), NONE), ((MAX, 0, 0, 0), NONE)]
    yield ("outside_faces", (2, 4, 8, 16), 7,
           "k == ((a >> 1u) | (b >> 2u) | (c >> 3u) | (d >> 4u))", rows, None)

    # 7. On (32,5) the shift must trap before division. Skipping directly
    # to the unconditional winner at 3 would hide both faults and an earlier 1.
    yield ("fault_priority", (32, 5), 4,
           "k == 3u || (k == 1u && (1u << a) / (b - 5u) == 8u)",
           [((0, 0), 3), ((31, 4), 3), ((3, 6), 1), ((31, 5), DIV),
            ((32, 4), SHIFT), ((32, 5), SHIFT), ((MAX, 5), SHIFT)], None)

    # 8. A trap one step before an otherwise guaranteed final solution.
    # With a masked shift count, or if k=33 is tried first, this would pass.
    yield ("trap_before_last", (20,), 34,
           "k == 33u || (a == 19u && (1u >> k) == 2u)",
           [], ("predicate traps", (19,), 32))


def program(dims, limit, predicate):
    args = "abcd"[:len(dims)]
    params = ", ".join(f"{x}: u32" for x in args)
    box = ", ".join(f"{n}u" for n in dims)
    tail = "".join(f"        let {x} = u32(parse(read_line()));\n" for x in args[1:])
    return f"""discover fn probe({params}) -> u32 over ({box}) {{
    first k in {limit}u {{ {predicate} }}
}}
fn main() {{
    while true {{
        let line = read_line();
        if eof() {{ break; }}
        let a = u32(parse(line));
{tail}        print(show(probe({', '.join(args)})));
    }}
}}
"""


def invoke(cmd, root, data=""):
    return subprocess.run(cmd, input=data, capture_output=True, text=True,
                          timeout=15, cwd=root, env=dict(os.environ, TMPDIR=str(root)))


def check_case(goodboy, flags, root, case):
    name, dims, limit, pred, rows, reject = case
    src, exe = root / "case.boy", root / "app"
    src.write_text(program(dims, limit, pred), encoding="utf-8")
    p = invoke([goodboy, "release", str(exe), *flags, str(src)], root)
    if reject:
        why, point, k = reject
        witness = [rf"\b{x}\s*=\s*{n}\b" for x, n in zip("abcd", point)]
        if k is not None:
            witness.append(rf"\bcandidate\s+{k}\b")
        if (p.returncode != 1 or exe.exists() or why not in p.stderr
                or not all(re.search(r, p.stderr) for r in witness)):
            raise ValueError(f"expected refusal {reject}, got {p.returncode}: {p.stderr[:600]}")
        return
    if p.returncode or not exe.is_file():
        raise ValueError(f"release failed ({p.returncode}): {p.stderr[:600]}")
    # Batch the successful calls. Each failing call needs its own process.
    ok = [(point, v) for point, v in rows if isinstance(v, int)]
    p = invoke([str(exe)], root, "".join(f"{x}\n" for xs, _ in ok for x in xs))
    expected = "".join(f"{v}\n" for _, v in ok)
    if p.returncode or p.stderr or p.stdout != expected:
        got = p.stdout.splitlines()
        for i, (point, v) in enumerate(ok):
            if i >= len(got) or got[i] != str(v):
                raise ValueError(f"{point}: expected {v}, got {got[i:i+1]}, "
                                 f"exit {p.returncode} {p.stderr[:300]}")
        raise ValueError(f"unexpected output or exit {p.returncode}: "
                         f"{p.stdout[len(expected):][:100]!r} {p.stderr[:300]!r}")
    for point, reason in rows:
        if isinstance(reason, str):
            p = invoke([str(exe)], root, "".join(f"{x}\n" for x in point))
            if (p.returncode, p.stdout, p.stderr.strip()) != (2, "", "goodboy: " + reason):
                raise ValueError(f"{point}: expected {reason}, got "
                                 f"{p.returncode} {p.stdout[:100]!r} {p.stderr[:300]!r}")


def main():
    if len(sys.argv) != 2 or not os.path.isabs(sys.argv[1]) or not os.access(sys.argv[1], os.X_OK):
        sys.exit("usage: python3 test.py /absolute/path/to/goodboy")
    if hasattr(os, "getpriority"):
        os.nice(max(0, 15 - os.getpriority(os.PRIO_PROCESS, 0)))
    passed = total = 0
    for mode, flags in [("default", []), ("source", ["--discovery=source"])]:
        for case in cases():
            total += 1
            try:
                with tempfile.TemporaryDirectory(prefix="first-") as d:
                    check_case(sys.argv[1], flags, Path(d).resolve(), case)
            except (ValueError, OSError, subprocess.TimeoutExpired) as e:
                print(f"FAIL {mode} {case[0]}: {e}", file=sys.stderr)
            else:
                passed += 1
                print(f"PASS {mode} {case[0]}")
    print(f"{passed}/{total} passed")
    return int(passed != total)


if __name__ == "__main__":
    sys.exit(main())
