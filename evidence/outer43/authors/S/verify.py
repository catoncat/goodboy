"""Reproducible checks only. No path reconstruction or puzzle interface."""

from itertools import product
from random import Random
from statistics import mean
from worlds import step

N = 7 ** 6
SEED = 270101
PER_LENGTH = 256
LETTERS = range(7)
ACTIONS = range(5)
EXAMPLE = (2, 6, 3, 0, 5, 1)
VECTORS = (
    ("210122", "552044", "042115", "664113", "321213"),
    ("503621", "152463", "564103", "563024", "564031"),
    ("105056", "501015", "015364", "510554", "150612"),
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def full_check(w):
    fixed = []
    for a in ACTIONS:
        require(step(w, EXAMPLE, a) == tuple(map(int, VECTORS[w][a])), (w, a))
        seen = bytearray(N)
        count = 0
        for x in product(LETTERS, repeat=6):
            y = step(w, x, a)
            if type(y) is not tuple or len(y) != 6 or any(
                    type(d) is not int or not 0 <= d < 7 for d in y):
                raise AssertionError((w, a, x, y))
            if step(w, x, a) != y:
                raise AssertionError(("repeat", w, a, x))
            i, j, k, l, m, n = y
            key = ((((i*7 + j)*7 + k)*7 + l)*7 + m)*7 + n
            if seen[key]:
                raise AssertionError(("duplicate", w, a, x, y))
            seen[key] = 1
            count += x == y
        require(sum(seen) == N, (w, a))
        fixed.append(count)
    print(f"  exhaustive checks PASS, fixed points per action {fixed}")


def random_state(rng):
    return tuple(rng.randrange(7) for _ in range(6))


def profile(x):
    return sorted(x.count(i) for i in LETTERS)


def structure_check(w):
    rng = Random(SEED + 100)
    zero = (0,) * 6
    affine_fail, profile_fail = [], []
    for a in ACTIONS:
        base = step(w, zero, a)
        af = pf = 0
        for _ in range(128):
            x, y = random_state(rng), random_state(rng)
            u, v = step(w, x, a), step(w, y, a)
            total = tuple((i + j) % 7 for i, j in zip(x, y))
            predicted = tuple((i + j - k) % 7 for i, j, k in zip(u, v, base))
            af += step(w, total, a) != predicted
            pf += profile(x) != profile(u)
        affine_fail.append(af)
        profile_fail.append(pf)
    require(all((n == 0) == (w == 0) for n in affine_fail), (w, affine_fail))
    require(all((n == 0) == (w == 1) for n in profile_fail), (w, profile_fail))
    print("  affine identity violations / 128 per action", affine_fail)
    print("  multiplicity violations / 128 per action", profile_fail)


def distribution(w):
    rng = Random(SEED)
    short, sizes, equal, distinct = [], [], 0, 0
    for length in range(5, 11):
        hits = 0
        for _ in range(PER_LENGTH):
            x = random_state(rng)
            y = x
            for _ in range(length):
                y = step(w, y, rng.randrange(5))
            # Aggregate short-word images. No words or predecessor links kept.
            one = {step(w, x, a) for a in ACTIONS}
            two = {step(w, s, a) for s in one for a in ACTIONS}
            three = {step(w, s, a) for s in two for a in ACTIONS}
            near = {x} | one | two | three
            sizes.append(len(near))
            hits += y in near
            equal += y == x
            distinct += len(one) == 5
        short.append(hits)
    total = len(sizes)
    require(sum(short) < total / 4, (w, short))
    print(f"  targets reachable in 0..3 by length 5..10 (each / {PER_LENGTH}) {short}")
    print(f"  short {sum(short)}/{total} = {sum(short)/total:.2%}, unchanged {equal}/{total}")
    print(f"  distinct first moves {distinct}/{total}, mean radius-3 size {mean(sizes):.2f}/156")


if __name__ == "__main__":
    print(f"seed={SEED}, {N} states x 5 actions x 3 worlds = {N*15} transitions")
    print("Exhaustive type/range, repeatability, bijectivity and 15 regression vectors.")
    print("Independent uniform starts and actions, stratified by generating length.")
    for world in range(3):
        print(f"world {world}")
        full_check(world)
        structure_check(world)
        distribution(world)
    print("PASS")
