"""Deterministic, offline checks for the private test author. No route output."""
from itertools import combinations, product
from random import Random

from worlds import step

DIGITS = range(7)
ACTIONS = range(5)
N = 7**6
SEED = 0x47524231
PER_LENGTH = 256


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def check_domain(w):
    images = [bytearray(N) for _ in ACTIONS]
    fixed = collisions = 0
    for s in product(DIGITS, repeat=6):
        successors = [step(w, s, a) for a in ACTIONS]
        collisions += len(set(successors)) < 5
        for a, t in enumerate(successors):
            if type(t) is not tuple or len(t) != 6:
                raise AssertionError((w, s, a, t))
            code = 0
            for x in t:
                if type(x) is not int or x < 0 or x > 6:
                    raise AssertionError((w, s, a, t))
                code = code * 7 + x
            images[a][code] = 1
            fixed += s == t
    print("  checked transitions:", 5*N, "  fixed:", fixed,
          "  states with action collisions:", collisions)
    print("  image sizes by action:", [row.count(1) for row in images])


def draw(rng):
    return tuple(rng.randrange(7) for _ in range(6))


def check_structure(w):
    rng = Random(SEED + 1)
    pairs = list(combinations(ACTIONS, 2))
    fails = [0] * 5
    differs = [0] * len(pairs)
    for _ in range(128):
        s, u, v = draw(rng), draw(rng), draw(rng)
        su = tuple((i+j) % 7 for i, j in zip(s, u))
        sv = tuple((i+j) % 7 for i, j in zip(s, v))
        suv = tuple((i+j) % 7 for i, j in zip(su, v))
        for a in ACTIONS:
            corners = [step(w, p, a) for p in (s, su, sv, suv)]
            require(step(w, s, a) == corners[0], (w, s, a, "replay"))
            fails[a] += any((i-j-k+l) % 7 for i, j, k, l in zip(*corners))
        for j, (a, b) in enumerate(pairs):
            differs[j] += step(w, step(w, s, a), b) != step(w, step(w, s, b), a)
    print("  affine identity failures / 128 by action:", fails)
    print("  action pairs seen to disagree in opposite orders:", sum(map(bool, differs)), "/ 10")
    require(min(fails) > 0 and any(differs), (w, "structure"))


def check_distribution(w):
    # The same stream of starting states and action words is used for each world.
    rng = Random(SEED)
    total = 6 * PER_LENGTH
    near = changed = equal = 0
    endpoints = set()
    print("  length   trials   same   within 0..3   mean changed coordinates")
    for length in range(5, 11):
        hits = unchanged = distance = 0
        for _ in range(PER_LENGTH):
            s = draw(rng)
            t = s
            for _ in range(length):
                t = step(w, t, rng.randrange(5))
            endpoints.add(t)
            distance += sum(i != j for i, j in zip(s, t))
            unchanged += s == t
            # Enumerate only the short controls, without storing words or parents.
            layer = {s}
            short = {s}
            for _ in range(3):
                layer = {step(w, p, a) for p in layer for a in ACTIONS}
                short.update(layer)
            hits += t in short
        print(f"  {length:6d}   {PER_LENGTH:6d}   {unchanged:4d}   {hits:11d}   {distance/PER_LENGTH:8.3f}")
        near += hits
        equal += unchanged
        changed += distance
    print(f"  within 0..3: {near}/{total} ({near/total:.2%})   same: {equal}/{total}")
    print(f"  distinct targets: {len(endpoints)}/{total}   mean changed: {changed/total:.3f}")
    require(near < total * 0.1, (w, "short-route rate"))


if __name__ == "__main__":
    print(f"states={N}  actions=5  seed={SEED}  samples/length={PER_LENGTH}")
    for world in range(3):
        print(f"world {world}")
        check_domain(world)
        check_structure(world)
        check_distribution(world)
    print("PASS")
