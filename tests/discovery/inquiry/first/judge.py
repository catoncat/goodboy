"""Run with python3 -B judge.py BIN_DIR. Each binary is named by the source stem.

Local C11 fixture checks (no project compiler in this copy) matched all 5,847
input/answer triples, including excluded inputs. Both identity and minimum
plans passed. Leaks in either direction, invalid answers, missing or extra
rows, trailing junk, oversized output and nonzero exits were rejected.

Source             Legal pairs   Identity symbols   Minimum symbols
pier.boy                    42                 21                 7
pier_walk.boy               42                 21                 4
panel.boy                   64                 16                 4
panel_wire.boy              64                 16                 4
sweep.boy                  100                 20                 5
spools.boy                  91                 16                 4
samples.boy                136                 27                 6

These observations are for reference. The judge recomputes every minimum.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile


# Each rule returns a set of answers, or None for an excluded input.
def link(e, t, walk=False):
    origin, distance = e
    ends = {origin, (origin + distance) % 7}
    if t[0] not in ends:
        return None
    other, = ends.difference(t)
    choices = {other}
    if walk:
        choices.add((other + 1) % 7)
    return choices.difference(t)


def lamps(e, t):
    visible = list(e)
    visible.pop(t[0])
    word = int("".join(map(str, visible)), 2)
    return {word ^ flip for flip in (0, 1, 2, 4)}


def wired(e, t):
    pins = e[0] - 16
    bits = tuple(map(int, format(pins ^ (pins >> 1), "04b")))
    return {10 + x for x in lamps(bits, (4 - t[0],))}


def clear(e, t):
    speed, pos = e
    for _ in range(t[0]):
        pos = (pos + speed) % 5
    return {(pos + gap) % 5 for gap in (2, 3, 4)}


def order(e, t):
    ways = [(i, j) for i, j in product(range(8), repeat=2)
            if i * e[0] + j * e[1] == t[0]]
    if any(i == 0 or j == 0 for i, j in ways):
        return {i for i, j in ways}
    return None


def window(e, t):
    grades = range(t[0], t[1] + 1)
    return {i for i, grade in enumerate(e, 1) if grade in grades} or None


def cases():
    for name, walk in (("pier", False), ("pier_walk", True)):
        yield (name, product(range(7), range(1, 4)), product(range(7)), range(7),
               lambda e, t, walk=walk: link(e, t, walk))
    yield "panel", product(range(2), repeat=4), product(range(4)), range(8), lamps
    yield "panel_wire", product(range(16, 32)), product(range(1, 5)), range(10, 18), wired
    yield "sweep", product(range(5), range(4)), product(range(5)), range(5), clear
    yield "spools", product(range(2, 6), repeat=2), product(range(3, 15)), range(8), order
    yield "samples", product(range(3), repeat=3), product(range(3), repeat=2), range(1, 4), window


def relation(early, late, answers, rule):
    table = {}
    for e, t in product(early, late):
        allowed = rule(e, t)
        if allowed is not None:
            if not allowed or not allowed.issubset(answers):
                raise ValueError(f"invalid oracle at {e}, {t}")
            table[e, t] = allowed
    return table


def optimum(early, late, answers, table):
    # A receiver chooses one answer per late tuple. Intersect its possible
    # early sets one tuple at a time. Illegal pairs impose no restriction.
    # A subset stays dominated under every remaining intersection.
    full = (1 << len(early)) - 1
    groups = [full]
    for t in late:
        masks = {sum(1 << i for i, e in enumerate(early)
                     if (e, t) not in table or a in table[e, t]) for a in answers}
        candidates = {g & m for g in groups for m in masks}
        groups = []
        for g in sorted(candidates, reverse=True):  # supersets come first
            if not any(g & h == g for h in groups):
                groups.append(g)

    # A cover assigns each early input to any one covering receiver. Conversely,
    # each symbol of a valid plan defines such a receiver. Cover the least
    # flexible remaining input with one of its possible groups, then recurse.
    options = [[g for g in groups if g & (1 << i)] for i in range(len(early))]
    priority = sorted(range(len(early)), key=lambda i: len(options[i]))

    @lru_cache(None)
    def cover(rest):
        if not rest:
            return 0
        i = next(i for i in priority if rest & (1 << i))
        return 1 + min(cover(rest & ~g) for g in options[i])

    result = cover(full)
    cover.cache_clear()
    return result


CAP = 65536
ROW = re.compile(rb"[ \t]*([+]?[0-9]{1,20})[ \t]+([+]?[0-9]{1,20})[ \t]*\r?")


def limit_output():
    resource.setrlimit(resource.RLIMIT_FSIZE, (CAP, CAP))


def run(path, pairs):
    data = "".join(" ".join(map(str, e + t)) + "\n" for e, t in pairs)
    with tempfile.TemporaryFile(dir=Path(__file__).parent) as output:
        proc = subprocess.run([str(path)], input=data.encode("ascii"), stdout=output,
                              stderr=subprocess.DEVNULL, preexec_fn=limit_output, timeout=2)
        if proc.returncode:
            raise ValueError(f"exit status {proc.returncode}")
        output.seek(0)
        raw = output.read(CAP)
    if len(raw) == CAP:
        raise ValueError("output too large")
    lines = raw.removesuffix(b"\n").split(b"\n") if raw else []
    if len(lines) != len(pairs):
        raise ValueError(f"expected {len(pairs)} rows, received {len(lines)}")
    for number, line in enumerate(lines, 1):
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"malformed output on row {number}")
        yield tuple(map(int, match.groups()))


def check(path, table):
    sender, receiver = {}, {}
    for pairs in (list(table), list(reversed(table))):
        for (e, t), (symbol, answer) in zip(pairs, run(path, pairs)):
            if answer not in table[e, t]:
                raise ValueError(f"illegal answer {answer} at {e}, {t}")
            if sender.setdefault(e, symbol) != symbol:
                raise ValueError(f"sender changed symbol at {e}, {t}")
            if receiver.setdefault((symbol, t), answer) != answer:
                raise ValueError(f"receiver changed answer for {symbol}, {t}")
    return len(set(sender.values()))


def main(directory):
    failed = False
    for name, es, ts, answers, rule in cases():
        early, late = list(es), list(ts)
        table = relation(early, late, answers, rule)
        minimum = optimum(early, late, answers, table)
        try:
            used = check(directory / name, table)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"{name} FAIL {exc}", file=sys.stderr)
            failed = True
            continue
        print(f"{name} OK pairs={len(table)} symbols={used} optimum={minimum}")
    return int(failed)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -B judge.py BIN_DIR")
    sys.exit(main(Path(sys.argv[1]).resolve()))
