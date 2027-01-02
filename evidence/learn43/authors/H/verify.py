"""Independent, single-process checks. Never print a problem or an answer."""
from collections import Counter
from hashlib import sha256
import operator
from pathlib import Path
from random import Random
import re
import resource
import sys
import time

import bank

START = time.process_time()
FULL = (0, 1947331, 3618049379, 2**32 - 1)
GRID = tuple((x, y) for x in range(-28, 29) for y in range(-28, 29))
LEAVES = {c: tuple(p[i] for p in GRID) for i, c in enumerate("xy")}
LEAVES.update({str(i): (i,) * len(GRID) for i in range(2)})
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "a": abs,
       "m": max, "n": min}
SMALL = [i for i, (x, y) in enumerate(GRID) if max(abs(x), abs(y)) <= 3]
rng = Random(70123)
PANELS = [rng.sample(SMALL, 12) for _ in range(32)]


def inspect(expr):
    pos = 0
    peak = 28

    def parse():
        nonlocal pos, peak
        token = expr[pos]
        pos += 1
        if token in LEAVES:
            return LEAVES[token]
        fn = OPS[token]
        left = parse()
        vals = tuple(map(fn, left)) if token == "a" else tuple(map(fn, left, parse()))
        peak = max(peak, max(vals), -min(vals))
        assert peak < 10**9
        return vals

    vals = parse()
    assert pos == len(expr)
    return vals, peak


def shape(rows):
    assert type(rows) is list and len(rows) == 140
    assert len({e for _, e in rows}) == 140
    counts = Counter()
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        category, e = row
        assert type(category) is str and re.fullmatch("[A-Za-z_]+", category)
        assert type(e) is str and 1 <= len(e) <= 75 and re.fullmatch(r"[xy01+*mna-]+", e)
        counts[sum(c in OPS for c in e)] += 1
    assert set(counts) <= set(range(3, 10))
    assert sum(counts[k] for k in range(5, 10)) == 110
    assert sorted(Counter(c for c, _ in rows).values()) == [10] * 14
    return counts


def main():
    print("Python", sys.version.split()[0], "bank.py SHA256", sha256(Path(bank.__file__).read_bytes()).hexdigest())
    first = {s: bank.problems(s, 0)[0] for s in (1, 2)}
    signatures = {1: set(), 2: set()}
    for seed in FULL:
        for s in (1, 2):
            rows = bank.problems(s, seed)
            assert first[s] == rows[0] and rows == bank.problems(s, seed)
            counts = shape(rows)
            small = set()
            peak = maxfreq = 0
            fewest = 49
            panels = [Counter() for _ in PANELS]
            for _, expr in rows:
                vals, bound = inspect(expr)
                peak = max(peak, bound)
                sig = tuple(vals[i] for i in SMALL)
                small.add(sig)
                freq = Counter(sig)
                maxfreq = max(maxfreq, max(freq.values()))
                fewest = min(fewest, len(freq))
                assert sum(sig[i] != sig[i+7] for i in range(42)) >= 15
                assert sum(sig[i] != sig[i+1] for i in range(48) if i % 7 < 6) >= 15
                for panel, pts in zip(panels, PANELS):
                    panel[tuple(vals[i] for i in pts)] += 1
            assert len(small) == 140 and maxfreq <= 15 and fewest >= 7
            signatures[s].update(small)
            isolated = sum(sum(c == 1 for c in p.values()) for p in panels)
            print(f"seed={seed} split={s} distinct={len(small)} ops[3..9]={[counts[i] for i in range(3,10)]}",
                  f"max_len={max(len(e) for _,e in rows)} max_abs_node={peak}",
                  f"min_outputs={fewest} max_mass={maxfreq}/49 panel_unique={isolated}/{140*len(panels)}")
    assert signatures[1].isdisjoint(signatures[2])
    print("PASS full grid 57x57, all nodes, 4 seeds x 2 splits x 140. Cross-split collisions=0 including different seeds.")
    stress = Random(385620)
    for s in (1, 2):
        seen = set()
        for _ in range(64):
            seed = stress.getrandbits(32)
            rows = bank.problems(s, seed)
            shape(rows)
            assert rows[0] == first[s]
            seen.add(tuple(rows))
        assert len(seen) == 64
    print("PASS additional 64 seeds per split, fixed first entries, distinct ordered banks, quotas and syntax.")
    print("CPU seconds %.3f, peak RSS %.2f MiB" % (time.process_time() - START,
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024)))


if __name__ == "__main__":
    main()
