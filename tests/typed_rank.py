"""End-to-end differential tests for checked Goodboy rank statements.

Run from the repository root with python3 tests/typed_rank.py [path/to/goodboy].
No C reference implementation is used.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

MASK = 2**32 - 1
COMPILER = Path(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy").resolve()

# Calls in both the length expression and producer must be observed in order.
HELPERS = """
fn length_once(tally: [u32], count: u32) -> u32 {
    tally[0u] = tally[0u] + 1u;
    return count;
}
fn note(tally: [u32], value: u32) -> u32 {
    tally[1u] = tally[1u] * 167u + value;
    return value;
}
fn read_u32() -> u32 { return u32(parse(read_line())); }
"""

# Expose individual elements, final state and call effects separately. The
# checksum includes both arrays in their own order and an indirect access.
TEMPLATE = """
fn NAME(seed: u32, n: u32, query: u32) -> u32 {
    let tally = new u32[2u];
    let count = n;
    rank keys, ids TIES by i in length_once(tally, n) {
        PRODUCE
    }
    if len(keys) != count || len(ids) != count { return 3735928559u; }
    if query < count { return keys[query]; }
    if query < count * 2u { return ids[query - count]; }
    if query == count * 2u { return seed; }
    if query == count * 2u + 1u { return tally[0u]; }
    if query == count * 2u + 2u { return tally[1u]; }
    if query == count * 2u + 3u { return n; }
    if query == 4294967294u { return keys[count]; }
    if query == 4294967293u { return ids[count]; }
    var h = 7919u;
    each j in count {
        let id = ids[j];
        h = h * 131u + (keys[j] ^ id);
        h = h * 37u + keys[id] + j;
    }
    return h;
}
"""

AFFINE = [
    # Include reversed operands, ties, full-width keys, wraparound and
    # producers which do not depend on the incoming state.
    ("stream", 1664525, 1013904223, 20, False),
    ("flip", 1664525, 1013904223, 20, True),
    ("wide", 13579, 345, 0, False),
    ("sparse", 747796405, 2891336453, 16, True),
    ("ties", 214013, 2531011, 30, True),
    ("equal_keys", 0, MASK, 31, True),
    ("wrap", MASK, MASK, 25, False),
]

# These differ from an eligible recurrence by one dependency or side effect.
# Each reference step returns (state, key, observed side effect, mutable n).
def observed(s, i, seen, n):
    s = (s * 1664525 + 1013904223) & MASK
    return s, s >> 20, (seen * 167 + s) & MASK, n


def indexed(s, i, seen, n):
    s = (s * 7 + i) & MASK
    return s, s & 31, seen, n + 1


def other_value(s, i, seen, n):
    return (s * 7 + 5) & MASK, i >> 2, seen, n


def changing_shift(s, i, seen, n):
    s = (s * 7 + 5) & MASK
    return s, s >> (i & 31), seen, n


def skew(s, i, seen, n):
    s = (s + 17) & MASK
    return s, (s % 13 if i % 19 == 0 else 0), seen, n


GENERAL = [
    ("effects", False, "seed = seed * 1664525u + 1013904223u; yield note(tally, seed) >> 20u;", observed),
    ("indexed", True, "n = n + 1u; seed = seed * 7u + i; yield seed & 31u;", indexed),
    ("other", True, "seed = seed * 7u + 5u; yield i >> 2u;", other_value),
    ("variable", False, "seed = seed * 7u + 5u; yield seed >> (i & 31u);", changing_shift),
    ("repeat", True, """seed = seed + 17u;
        var part = 0u;
        if i % 19u == 0u { part = seed % 13u; }
        yield part & 15u;""", skew),
]

# Verify both directions of the same data stream and the compiler's choice
# separately, so replacing the optimized lowering by a correct slow path is
# visible as a regression.
def cases():
    for name, a, b, shift, reverse in AFFINE:
        product = f"{a}u * seed" if reverse else f"seed * {a}u"
        body = f"seed = {product} + {b}u; yield seed >> {shift}u;"

        def advance(s, i, seen, n, multiplier=a, offset=b, bits=shift):
            s = (s * multiplier + offset) & MASK
            return s, s >> bits, seen, n

        yield name, reverse, body, advance
    yield from GENERAL


def expected(seed, count, reverse, advance):
    keys = []
    observed_value, n = 0, count
    for i in range(count):
        seed, key, observed_value, n = advance(seed, i, observed_value, n)
        keys.append(key)
    indices = range(count - 1, -1, -1) if reverse else range(count)
    ids = sorted(indices, key=keys.__getitem__)
    if count <= 33:
        for pos in range(count):
            yield pos, keys[pos]
            yield count + pos, ids[pos]
    elif count:
        for pos in (0, count // 2, count - 1):
            yield pos, keys[pos]
            yield count + pos, ids[pos]
    for j, result in enumerate((seed, 1, observed_value, n)):
        yield count * 2 + j, result
    h = 7919
    for j, idx in enumerate(ids):
        h = (h * 131 + (keys[j] ^ idx)) & MASK
        h = (h * 37 + keys[idx] + j) & MASK
    yield MASK, h


def requests(name, rev, step):
    for count in (0, 1, 2, 3, 4, 17, 31, 32, 33, 255, 256, 257, 4099, 8209):
        for seed in (0, 0x4BE18963, MASK):
            for view, value in expected(seed, count, rev, step):
                yield seed, count, view, value
    if name in ("stream", "flip", "sparse"):
        for view, value in expected(401, 65537, rev, step):
            yield 401, 65537, view, value


INVALID = [
    ("rank a, b by i in n { yield true; }", "expected u32"),
    ("rank a, b by i in n { yield 4; }", "expected u32"),
    ("rank a, b by i in 3 { yield i; }", "expected u32"),
    ("rank a, b by i in n { seed = 1u; }", "yield"),
    ("rank a, b by i in n { return seed; yield i; }", "cannot return"),
    ("rank a, b by i in n { break; yield i; }", "outside a loop"),
    ("rank a, b by i in n { i = 1u; yield i; }", "mutable"),
    ("rank a, b by i in n { seed = seed * 7u + 5u; yield seed >> 32u; }", "shift"),
    ("rank a, b by i in n { seed = seed * 7 + 5u; yield seed >> 20u; }", "expected u32"),
    ("rank a, a by i in n { yield seed; }", "duplicate binding"),
    ("rank a, b by i in n { yield a[i]; }", "unknown variable"),
    ("rank a, b by i in n { rank c, d by j in n { yield j; } yield i; }", "nested rank"),
]


def run(*args, data="", failure=None):
    p = subprocess.run(args, text=True, input=data, capture_output=True, timeout=90)
    if failure is None and p.returncode == 0:
        return p.stdout
    if failure is not None and p.returncode > 0 and failure in p.stderr:
        return p.stderr
    raise AssertionError(f"{args} returned {p.returncode}, wanted {failure!r}: {p.stderr[:1200]}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        bad = folder / "bad.boy"
        for code, why in INVALID:
            bad.write_text(f"fn broken(seed: u32, n: u32) -> u32 {{ {code} return seed; }}\nfn main() {{}}\n")
            error = run(COMPILER, "check", bad, failure=why)
            if "bad.boy:1:" not in error:
                raise AssertionError(f"missing source location: {error}")
        program = folder / "rank.boy"
        source = HELPERS
        calls, inputs, answers = [], [], []
        for name, rev, body, step in cases():
            source += TEMPLATE.replace("NAME", name).replace("TIES", "reverse" if rev else "").replace("PRODUCE", body)
            batch = list(requests(name, rev, step))
            calls.append(f"    each i in {len(batch)}u {{ print(show({name}(read_u32(), read_u32(), read_u32()))); }}")
            for seed, count, view, value in batch:
                inputs.append(f"{seed}\n{count}\n{view}\n")
                answers.append(((name, seed, count, view), str(value)))
        program.write_text(source + """
fn main() {
    if argc() != 0u {
        print(show(stream(23u, 5011u, u32(parse(arg(0u))))));
        return;
    }
""" + "\n".join(calls) + "\n}\n")
        run(COMPILER, "check", program)
        output = run(COMPILER, "emit", program)
        paths = re.findall(r"RC_PROVEN_(AFFINE|RANK_WITH)\(", output)
        wanted = ["AFFINE"] * len(AFFINE) + ["RANK_WITH"] * len(GENERAL)
        if paths != wanted:
            raise AssertionError(f"unexpected rank lowering {paths}, wanted {wanted}")
        data = "".join(inputs)
        app = folder / "rank"
        for mode in ("build", "release"):
            run(COMPILER, mode, app, program)
            got = run(app, data=data).splitlines()
            if len(got) != len(answers):
                raise AssertionError(f"{mode}: {len(got)} answers, expected {len(answers)}")
            for (request, expected_value), actual in zip(answers, got):
                if actual != expected_value:
                    raise AssertionError(f"{mode}: {request} returned {actual}, expected {expected_value}")
            for query in (MASK - 1, MASK - 2):
                run(app, str(query), failure="index out of bounds")
        print(f"typed rank: {len(answers)} answers per build, {len(INVALID)} diagnostics, "
              f"{len(AFFINE)} affine and {len(GENERAL)} general producers")


if __name__ == "__main__":
    main()
