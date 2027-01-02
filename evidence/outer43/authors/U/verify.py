"""Run from the directory containing worlds.py with Python 3. No path solver."""
from itertools import product
from random import Random
from time import process_time

from worlds import step

N = 7**6
ACTIONS = range(5)
SEED = 730291
PER_LENGTH = 100


def exhaust(w):
    loops = []
    for a in ACTIONS:
        seen = bytearray(N)
        fixed = 0
        for s in product(range(7), repeat=6):
            t = step(w, s, a)
            assert type(t) is tuple and len(t) == 6
            code = 0
            for x in t:
                assert type(x) is int and 0 <= x < 7
                code = code * 7 + x
            assert not seen[code], (w, a, s)
            seen[code] = 1
            fixed += t == s
        assert all(seen)
        loops.append(fixed)
    return loops


def random_state(rng):
    return tuple(rng.randrange(7) for _ in range(6))


def diagnostics(w):
    rng = Random(SEED + 1)
    noncommuting = set()
    spread = set()
    nonlinear = set()
    for _ in range(64):
        s = random_state(rng)
        u = random_state(rng)
        v = tuple((2*y-x) % 7 for x, y in zip(s, u))
        i = rng.randrange(6)
        r = s[:i] + ((s[i]+1) % 7,) + s[i+1:]
        for a in ACTIONS:
            t = step(w, s, a)
            assert t == step(w, s, a)
            spread.add(sum(x != y for x, y in zip(t, step(w, r, a))))
            mid = step(w, u, a)
            if step(w, v, a) != tuple((2*y-x) % 7 for x, y in zip(t, mid)):
                nonlinear.add(a)
            for b in range(a):
                if step(w, t, b) != step(w, step(w, s, b), a):
                    noncommuting.add((b, a))
    assert noncommuting
    return len(noncommuting), sorted(spread), sorted(nonlinear)


def distribution(w):
    # Only collect endpoints of fixed short words. No paths, parents or
    # target-guided expansion. Use identical sampled inputs across worlds.
    rng = Random(SEED)
    counts = [0] * 5
    short = []
    for length in range(5, 11):
        before = counts[4]
        for _ in range(PER_LENGTH):
            start = goal = random_state(rng)
            for _ in range(length):
                goal = step(w, goal, rng.randrange(5))
            first = {step(w, start, a) for a in ACTIONS}
            second = {step(w, x, a) for x in first for a in ACTIONS}
            third = {step(w, x, a) for x in second for a in ACTIONS}
            d = (0 if goal == start else 1 if goal in first else
                 2 if goal in second else 3 if goal in third else 4)
            counts[d] += 1
        short.append(PER_LENGTH - (counts[4] - before))
    print("  minimum length buckets [0,1,2,3,>=4]:", counts)
    print("  <=3 by generating length 5..10 (each /100):", short)
    print("  <=3 total: {}/{} ({:.2%})".format(
        sum(counts[:4]), sum(counts), sum(counts[:4])/sum(counts)))
    assert counts[4] > sum(counts) // 2

    # Endpoint diversity for exactly 5 actions; the 3125 words are implicit.
    sizes = []
    for _ in range(12):
        layer = {random_state(rng)}
        for _ in range(5):
            layer = {step(w, x, a) for x in layer for a in ACTIONS}
        sizes.append(len(layer))
    print("  distinct length-5 endpoints /3125, 12 starts, min/mean/max:",
          min(sizes), round(sum(sizes)/len(sizes), 1), max(sizes))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so assertions are active.")
    started = process_time()
    print("states =", N, "actions = 5, sample seed =", SEED)
    for w in range(3):
        print("world", w)
        print("  exhaustive range + bijection PASS, fixed points:", exhaust(w))
        pairs, widths, failures = diagnostics(w)
        print("  repeatability PASS, witnessed noncommuting pairs /10:", pairs)
        print("  observed Hamming distances for neighboring inputs:", widths)
        print("  actions with witnessed F7 affine violations:", failures)
        distribution(w)
    print("PASS:", 15*N, "exhaustive transitions plus sample diagnostics")
    print("CPU seconds: {:.3f}".format(process_time() - started))


if __name__ == "__main__":
    main()
