"""Run with Python 3.11+: python3 differential.py ./goodboy [seed]."""
import os
import random
import re
import subprocess
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory


def optimum(table):
    """Enumerate receiver functions, then cover early histories with the fewest."""
    columns = []
    for col in zip(*table):
        # None is a domain hole. An entirely unused column needs no decision.
        columns.append(set().union(*(s for s in col if s is not None)) or {None})
    covers = set()
    for replies in product(*columns):
        covers.add(sum(1 << i for i, row in enumerate(table)
                       if all(s is None or a in s for a, s in zip(replies, row))))
    full = (1 << len(table)) - 1
    reached = {0}
    for count in range(1, len(table) + 1):
        reached = {r | c for r in reached for c in covers}
        if full in reached:
            return count
    return None


def matrix(table):
    """Encode a relation as source, keeping the original as the oracle."""
    n, m = len(table), len(table[0])
    lines = [f"early x in 2..{n+1}", f"late y in 5..{m+4}", "answer z in 0..3",
             f"let cell = (x - 2) * {m} + y - 5"]
    for i, row in enumerate(table):
        for j, s in enumerate(row):
            other = f"cell != {i*m+j}"
            if s is None:
                lines.append("given " + other)
            else:
                choices = " || ".join(f"z == {a}" for a in sorted(s)) or "0"
                lines.append(f"accept {other} || {choices}")
    return "\n".join(lines), list(product(range(2, n+2))), list(product(range(5, m+5))), table


def arithmetic(rng):
    k, b = rng.randrange(2, 6), rng.randrange(1, 9)
    src = f"""early x in 1..3
early t in 0..1
late y in 0..1
late u in 2..3
answer z in 10..20
let n = (x - 2) * {b} + t - u
let d = y * 3 - {k} + u
let q = n / d
let r = n % d
given x != 3 || u == 2
accept d == 0 || z == 15 + (q * 2 - r + (n < 0 && !t || y)) % 6
given y != 1 || t
accept d != 0 || z == 10 + (d && q)"""
    early, late = list(product(range(1, 4), range(2))), list(product(range(2), (2, 3)))

    def div(a, d):
        return abs(a) // abs(d) * (-1 if (a < 0) != (d < 0) else 1)

    def cell(x, t, y, u):
        if (x == 3 and u != 2) or (y and not t):
            return None
        n, d = (x - 2) * b + t - u, 3 * y - k + u
        if not d:
            return {10}
        q = div(n, d)
        v = q * 2 - (n - d * q) + int((n < 0 and not t) or y)
        return {15 + v - 6 * div(v, 6)}

    return src, early, late, [[cell(*e, *l) for l in late] for e in early]


def cases(rng):
    yield matrix([[{0, 1}], [{1, 2}], [{0, 2}]])  # No common answer for all three.
    yield matrix([[{0, 2}, None, None], [None, {1}, None], [None, None, None],
                  [{0, 2, 3}, {1}, None]])
    yield matrix([[{0}, {1}], [{1}, {0}]])
    yield matrix([[{0}, None], [{1}, set()]])
    yield ("early x in 0..2\nanswer z in 999937..1000000\naccept z == 1000000 - x",
           [(0,), (1,), (2,)], [()], [[{1000000 - i}] for i in range(3)])
    yield ("early x in 0..1\nlate y in 0..1\nanswer z in 0..1\ngiven x != y\n"
           "accept z == (1 / (x - y) > 0)", [(0,), (1,)], [(0,), (1,)],
           [[None, {0}], [{1}, None]])
    yield ("early x in 0..64\nlate y in 0..2\nanswer z in 0..1\n"
           "let scale = 1 + (y == 1) + 63 * (y == 2)\naccept z == x / scale % 2",
           list(product(range(65))), list(product(range(3))),
           [[{(x >> bit) & 1} for bit in (0, 1, 6)] for x in range(65)])
    for _ in range(6):
        n, m = rng.randint(4, 7), rng.randint(2, 4)
        def draw():
            mask = rng.randrange(1, 16)
            return {a for a in range(4) if mask >> a & 1}
        yield matrix([[draw() if not (i + j) or rng.random() > .28 else None
                       for j in range(m)] for i in range(n)])
        yield arithmetic(rng)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def test(invoke, rng, src, early, late, table):
    best = optimum(table)
    info = invoke(src, 3 if best is None else 0)
    if best is None:
        return 0
    pairs = [(i, j) for i, row in enumerate(table) for j, s in enumerate(row) if s is not None]
    summary = re.search(r"verified (\d+) input pairs; symbols (\d+); minimal (\w+)", info)
    require(summary and summary.groups() == (str(len(pairs)), str(best), "yes"),
            f"expected {len(pairs)} legal pairs and minimum {best}, got {info}")
    match = re.search(r"^codes (.+)$", info, re.M)
    codes = list(map(int, match[1].split())) if match else []
    require(len(codes) == len(early) and min(codes) >= 0 and len(set(codes)) == best, info)
    common = {}
    for i, j in pairs:
        key = codes[i], j
        common[key] = common.get(key, table[i][j]) & table[i][j]
        require(common[key], f"infeasible check plan at {key}: {info}")

    # Check and run may choose different optimal encodings.
    rng.shuffle(pairs)
    pairs += pairs[::-1]
    data = "".join(" ".join(map(str, early[i] + late[j])) + "\n" for i, j in pairs)
    lines = invoke(src, 0, data).splitlines()
    require(len(lines) == len(pairs), f"expected {len(pairs)} replies, got {len(lines)}")
    sender, receiver = {}, {}
    for (i, j), line in zip(pairs, lines):
        symbol, answer = map(int, line.split())
        where = f"{early[i]} {late[j]} -> {line}"
        require(symbol >= 0 and sender.setdefault(i, symbol) == symbol, "sender changed: " + where)
        require(receiver.setdefault((symbol, j), answer) == answer, "receiver changed: " + where)
        require(answer in table[i][j], f"{where}, expected one of {table[i][j]}")
    require(len(set(sender.values())) == best, f"run used {sender}, optimum {best}")
    return len(pairs) // 2


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    driver = Path(sys.argv[1]).absolute()
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1729
    order = random.Random(seed + 1)
    with TemporaryDirectory() as work:
        path = Path(work) / "case.boy"

        def invoke(src, expected, data=None):
            path.write_text(src + "\n", encoding="utf-8")
            mode = ["check", "--explain"] if data is None else ["run"]
            p = subprocess.run([driver, *mode, path], text=True, input=data or "",
                               capture_output=True, env=dict(os.environ, TMPDIR=work), timeout=10)
            require(p.returncode == expected,
                    f"{mode}: expected exit {expected}, got {p.returncode}\n{p.stdout}{p.stderr}")
            return p.stdout + p.stderr if data is None else p.stdout

        total = 0
        try:
            for number, case in enumerate(cases(random.Random(seed)), 1):
                src = case[0]
                total += test(invoke, order, *case)
            bad = ["accept missing(x)", "accept 1 || missing(x)", "let u = missing(x)\naccept 1",
                   "accept x(0)", "let u = z\nlet v = u + x\ngiven v\naccept 1",
                   "accept later\nlet later = x"]
            for rule in bad:
                src = "early x in 0..1\nanswer z in 0..1\n" + rule
                invoke(src, 2)
        except (AssertionError, ValueError, subprocess.TimeoutExpired) as exc:
            sys.exit(f"seed {seed}\n{src}\n{exc}")
        print(f"seed {seed}: {number} relations, {total} legal pairs replayed twice, "
              f"{len(bad)} invalid programs rejected")


if __name__ == "__main__":
    main()
