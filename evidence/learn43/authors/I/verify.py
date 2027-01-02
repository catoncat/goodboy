"""Offline checks for the private release. Prints only aggregate statistics."""
from array import array
from collections import Counter
from itertools import product
import operator
from pathlib import Path
import random
import re
import resource
import sys
import time

sys.dont_write_bytecode = True
from bank import problems


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul,
          "m": max, "n": min}
SWAP = str.maketrans("xy", "yx")


def family(code):
    return min(code, code.translate(SWAP))


def parse(code, start=0):
    op = code[start]
    assert op in "xy01+-*mna"
    arity = 2 if op in BINARY else int(op == "a")
    end = start + 1
    edits = []
    for _ in range(arity):
        begin = end
        end, nested = parse(code, begin)
        edits.extend(nested)
        edits.append((start, None, code[begin:end]))
    return end, [(a, end if b is None else b, c) for a, b, c in edits]


def audit_api():
    state = random.getstate()
    unique = {}
    seeds = [0, 1, 2**31 - 1, 2**31, 2**32 - 1] + list(range(2, 65))
    for split in (1, 2):
        ref = problems(split, 0)
        assert len(ref) == 66 and type(ref) is list
        counts = Counter()
        for row in ref:
            assert type(row) is tuple and len(row) == 2
            tag, code = row
            assert re.fullmatch("[a-zA-Z_]+", tag)
            assert 0 < len(code) <= 75 and parse(code)[0] == len(code)
            ops = sum(s in "+-*mna" for s in code)
            assert 3 <= ops <= 9
            counts[ops] += 1
            key = family(code)
            assert key not in unique
            unique[key] = (split, tag)
        assert sum(v for k, v in counts.items() if k >= 5) >= 33
        orders = set()
        for seed in seeds:
            got = problems(split, seed)
            assert got == problems(split, seed)
            assert got[0] == ref[0] and len(got) == 66
            ids = tuple(family(c) for _, c in got)
            assert len(set(ids)) == 66
            assert all(unique[family(c)] == (split, label) for label, c in got)
            orders.add(ids)
            got.clear()
            assert len(problems(split, seed)) == 66
        assert len(orders) == len(seeds)
        print("split=%d rows=66 fixed_first=yes seeds_checked=%d ops=%s" %
              (split, len(seeds), dict(sorted(counts.items()))))
    assert random.getstate() == state
    for args in [(0, 0), (3, 0), (1, -1), (2, 2**32), (True, 0), (1, 1.0)]:
        try:
            problems(*args)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    print("families=%d maximum_program_length=%d" %
          (len(unique), max(map(len, unique))))
    return list(unique)


def evaluate(code, leaves, check_peak=False):
    stack, peak = [], 0
    for op in reversed(code):
        if op in leaves:
            values = leaves[op]
        elif op == "a":
            values = list(map(abs, stack.pop()))
        else:
            values = list(map(BINARY[op], stack.pop(), stack.pop()))
        if check_peak:
            peak = max(peak, max(values), -min(values))
        stack.append(values)
    assert len(stack) == 1
    return stack[0], peak


def audit_grid(codes, radius):
    axis = range(-radius, radius + 1)
    width = len(axis)
    size = width * width
    xx, yy = zip(*product(axis, repeat=2))
    leaves = {"x": xx, "y": yy, "0": [0] * size, "1": [1] * size}
    transpose = [i % width * width + i // width for i in range(size)]
    seen, variants = {}, []
    low_distinct, peak, high_mode = size, 0, 0
    least_step = least_edit = 1.0
    for idx, code in enumerate(codes):
        z, bound = evaluate(code, leaves, True)
        assert bound < 10**9
        peak = max(peak, bound)
        counts = Counter(z)
        low_distinct = min(low_distinct, len(counts))
        high_mode = max(high_mode, max(counts.values()) / size)
        dx = sum(i != j for i, j in zip(z, z[width:]))
        dy = sum(z[i] != z[i-1] for i in range(size) if i % width)
        least_step = min(least_step, min(dx, dy) / (size - width))
        for start, end, child in parse(code)[1]:
            alt = code[:start] + child + code[end:]
            other, _ = evaluate(alt, leaves)
            changed = sum(i != j for i, j in zip(z, other))
            least_edit = min(least_edit, changed / size)
        for values in (z, [z[i] for i in transpose]):
            packed = array("i", values)
            signature = packed.tobytes()
            assert seen.setdefault(signature, idx) == idx, "cross-family duplicate"
            if radius == 12:
                variants.append((idx, packed))
    assert len(set(seen.values())) == len(codes) == 132
    assert low_distinct >= 20 and high_mode < 0.30
    assert least_step > 0.25 and least_edit > 0.08
    print("radius=%d grid_points=%d independent_families=132 max_abs_node=%d" %
          (radius, size, peak))
    print("min_distinct=%d max_mode=%.4f min_adjacent_change=%.4f min_ablation_change=%.4f" %
          (low_distinct, high_mode, least_step, least_edit))
    if variants:
        rng = random.Random(89704311)
        ambiguous = 0
        trials = 1024
        for _ in range(trials):
            chosen = rng.sample(range(size), 12)
            groups = {}
            for i, vec in variants:
                key = tuple(vec[j] for j in chosen)
                groups.setdefault(key, set()).add(i)
            ambiguous += any(len(group) > 1 for group in groups.values())
        print("12_point_trials=%d trials_with_any_cross_family_tie=%d" %
              (trials, ambiguous))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    start = time.process_time()
    codes = audit_api()
    for r in (12, 28):
        audit_grid(codes, r)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    scale = 1024 ** 2 if sys.platform == "darwin" else 1024
    print("PASS  cpu_seconds=%.3f peak_rss_mib=%.2f" %
          (time.process_time() - start, peak / scale))
