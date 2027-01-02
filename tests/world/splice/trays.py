"""Two sensors inspect a tray of sixteen pouches.

Open each flagged pouch in the first task. In the second, group adjacent
flags, keep every double flag in a group if any exist and otherwise open
just the middle pouch (earlier on ties). The training and withheld tables
were fixed separately from the inference code. This test preserves both
the positive result and the refusal on the harder problem.
"""

from itertools import combinations, groupby
from pathlib import Path
import random
from statistics import median_low
import subprocess
import sys
from hashlib import sha256
from tempfile import TemporaryDirectory


# Hand-labelled trays. The first pouch is the low bit.
TEACHING = (
    (
        (0, 0, 0),
        (1, 0, 1),
        (0, 32768, 32768),
        (8, 8, 8),
        (3, 6, 7),
        (257, 4096, 4353),
        (255, 65280, 65535),
        (21845, 43690, 65535),
        (0x8136, 0x05A1, 0x85B7),
        (0x8020, 0xE30C, 0xE32C),
        (0x1248, 0x8241, 0x9249),
        (0xFFFF, 0x1080, 0xFFFF),
    ),
    (
        (0, 4, 4),
        (0x2000, 0x2000, 0x2000),
        (0x0001, 0x0002, 0x0001),
        (0xC000, 0, 0x4000),
        (0x0005, 0x0002, 0x0002),
        (0x000C, 0x0003, 0x0002),
        (0x000F, 0x0001, 0x0001),
        (0x0013, 0x001E, 0x0012),
        (0x0125, 0x00C2, 0x0042),
        (0x8038, 0x0019, 0x8019),
        (0xF00F, 0x0FF0, 0x0080),
        (0xFF00, 0x01FF, 0x0100),
        (0x3C08, 0xC00A, 0x100A),
        (0x007F, 0x7040, 0x2040),
        (0x7F3E, 0x2200, 0x2208),
        (0xFFFF, 0xFFFF, 0xFFFF),
    ),
)
INTERVALS = [range(lo, hi) for lo in range(16) for hi in range(lo + 1, 17)]


def reference(rule, a, b):
    """Count reports pouch by pouch, using lists of physical positions."""
    left, right = (f"{value:016b}"[::-1] for value in (a, b))
    votes = [int(x) + int(y) for x, y in zip(left, right)]
    chosen = []
    for flagged, positions in groupby(range(16), key=lambda i: votes[i] > 0):
        if flagged:
            incident = list(positions)
            doubles = [i for i in incident if votes[i] == 2]
            if rule == 0:
                chosen.extend(incident)
            elif doubles:
                chosen.extend(doubles)
            else:
                chosen.append(median_low(incident))
    return sum(2 ** i for i in chosen)


def draw(rng, source):
    if source == 0:
        return rng.getrandbits(16), rng.getrandbits(16)
    if source == 1:
        def sparse():
            return sum(1 << i for i in range(16) if rng.randrange(8) == 0)
        return sparse(), sparse()
    span = rng.choice(INTERVALS)
    doubles = set()
    if source == 3:
        count = rng.randint(1, min(3, len(span)))
        doubles.update(rng.sample(span, count))
    reports = [0, 0]
    for i in span:
        if i in doubles:
            reports[0] |= 1 << i
            reports[1] |= 1 << i
        else:
            reports[rng.randrange(2)] |= 1 << i
    return tuple(reports)


def tables():
    seen = set()
    examples, holdout = [], []
    for rule, trays in enumerate(TEACHING):
        if not 1 <= len(trays) <= 16:
            raise ValueError("Teaching count out of range")
        for a, b, label in trays:
            key = tuple(sorted((a, b)))
            if key in seen or reference(rule, a, b) != label:
                raise ValueError(f"Check hand label or duplicate for {rule} {a} {b}")
            seen.add(key)
            examples.append((rule, a, b, label))
    for rule in (0, 1):
        rng = random.Random(718221 + rule)
        for source in range(4):
            accepted = 0
            while accepted < 256:
                a, b = draw(rng, source)
                key = tuple(sorted((a, b)))
                if key in seen:
                    continue
                seen.add(key)
                holdout.append((rule, a, b, reference(rule, a, b)))
                accepted += 1
    return {"examples.tsv": examples, "holdout.tsv": holdout}


def encode(rows):
    return "".join("\t".join(map(str, row)) + "\n" for row in rows).encode("ascii")


def check(gb):
    root = Path(__file__).resolve().parents[3]
    data = tables()
    assert sha256(encode(data['examples.tsv'])).hexdigest() == '5f00a9c8ae85340f4eecc4fc9fd08a99421059aa57d65a5add0cf3126772c77a'
    assert sha256(encode(data['holdout.tsv'])).hexdigest() == '75d8ec6307f2881f4ce11826ceb972df63401c56eff54e44d1382450d49d2bc8'
    with TemporaryDirectory() as tmp:
        teach, apply = Path(tmp)/'teach', Path(tmp)/'apply'
        for exe, src in [(teach, root/'examples/estuary/teach.boy'), (apply, Path(__file__).with_suffix('.boy'))]:
            subprocess.run([gb, 'release', exe, src], check=True)

        def fit(rows):
            args = [str(v) for r in rows for v in r]
            return list(map(int, subprocess.check_output([teach, *args]).split()))

        def run(code, pairs):
            raw = ''.join(f'{a} {b}\n' for a, b in pairs)
            return list(map(int, subprocess.check_output([apply, str(code)], input=raw, text=True).split()))

        # One observation cannot distinguish a fixed stencil from a computation.
        for demo in [(1, 0, 1), (45000, 2787, 45000), (0, 0, 0), (30583, 4369, 4369)]:
            rule, other, a, b, x, y = fit([demo])
            assert rule and other and x != y
            for code, answer in [(rule, x), (other, y)]:
                assert run(code, [demo[:2], (a, b)]) == [demo[-1], answer]
                updated = fit([demo, (a, b, answer)])[0]
                assert updated and run(updated, [demo[:2], (a, b)]) == [demo[-1], answer]
        assert fit([(1, 1, 2)])[0] == 0
        assert fit([(3, 7, 7), (3, 7, 3)])[0] == 0
        assert fit([(0, 65535, 26265)])[:2] == [65536+26265, 0]
        # A single unobserved coordinate leaves two fixed masks.
        partial = (0, 65534, 42)
        one, two, a, b, x, y = fit([partial])
        assert {one, two} == {65536+42, 65536+43} and x ^ y == 1
        for rule, answer in [(one, x), (two, y)]:
            extra = (a, b, answer)
            assert fit([partial, extra]) == fit([extra, partial, extra]) == [rule, 0, 0, 0]
        # No pair of taps can respond to all three independent changes.
        conflict = [(0, 1, 0), (2, 3, 3), (4, 5, 5), (8, 9, 9)]
        assert fit(conflict)[0] == 0
        assert all(fit(subset)[0] for subset in combinations(conflict, 3))
        for rule, rows in enumerate(TEACHING):
            code, alt = fit(rows)[:2]
            assert (code, alt) == [(18, 0), (0, 0)][rule]
            if not code:
                print('Grouped inspection: no consistent two-tap program or stencil. No predictions.')
                continue
            opened = [(a, b, c) for r, a, b, c in data['holdout.tsv'] if r == rule]
            assert run(code, [(a, b) for a, b, _ in opened]) == [c for _, _, c in opened]
            print(f'Full inspection: {len(opened)} new trays matched. Rule {code}.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    check(sys.argv[1])
