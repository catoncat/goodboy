"""Independent v94 grouped minimax-regret fit. Memory on stdout, trace on stderr.

Run from the repository root with an optional pairs.txt path. Cost columns use
contiguous indices internally. Only the wire representation skips recipe 20.
Features 5..20 share one charge per path, including when used at both levels.
"""
from pathlib import Path
import sys


METHODS = range(25)
DEFAULT = Path("evidence/refine43/probe/pairs.txt")


def load(path):
    boxes = []
    group = None
    with path.open(encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            fields = line.split()
            if not fields:
                continue
            tag = fields[0]
            if tag == "box" and group is None:
                asks = int(fields[1])
                if not 0 <= asks <= 65:
                    raise ValueError(f"line {number}: invalid question count")
                group = []
            elif tag in ("pair", "93") and group is not None:
                continue
            elif tag == "94" and group is not None and len(fields) == 48:
                x = tuple(map(int, fields[1:22]))
                reads = int(fields[22])
                costs = tuple(map(int, fields[23:]))
                if not (0 <= min(x) and max(x) <= 64 and min(costs) >= 0 and reads >= 0):
                    raise ValueError(f"line {number}: feature or cost outside domain")
                baseline = min(costs)
                group.append((x, tuple(c - baseline for c in costs), 2 * reads))
            elif tag == "end" and group:
                boxes.append(group[:1] if asks == 65 else group)
                group = None
            else:
                raise ValueError(f"line {number}: invalid study record")
    if group is not None or not boxes:
        raise ValueError("incomplete or empty study")
    return boxes


def leaf(tree, x):
    i = 0
    paid = False
    while tree[i][0] != 99:
        feature, cut = tree[i]
        paid |= feature >= 5
        i = 2 * i + 1 + (x[feature] > cut)
    return i, paid


def score(boxes, tree):
    def replay(x, loss, fee):
        i, paid = leaf(tree, x)
        return loss[tree[i][1]] + (fee if paid else 0)
    return sum(max(replay(*row) for row in box) for box in boxes)


def peak(rows, floor):
    if len(rows) == 1 and floor == 0:
        return rows[0]
    return tuple(max(floor, *column) for column in zip(*rows))


def split(active, fixed, feature, cut, bound):
    # Each source may have rows on both sides AND in a fixed sibling.
    # Collapse all one-sided contributions before comparing pairs of methods.
    left, right = [0] * 25, [0] * 25
    both = []
    nl = nr = 0
    for floor, rows in active:
        lo, hi = [], []
        for x, free, paid in rows:
            (lo if x[feature] <= cut else hi).append(paid if feature >= 5 else free)
        nl += bool(lo)
        nr += bool(hi)
        if lo and hi:
            both.append((peak(lo, floor), peak(hi, floor)))
        else:
            total = left if lo else right
            for j, value in enumerate(peak(lo or hi, floor)):
                total[j] += value
    if min(nl, nr) < 2:
        return None
    result = None
    for i in METHODS:
        base = fixed + left[i]
        if base >= bound:
            continue
        costs = [base + v for v in right]
        for lo, hi in both:
            a = lo[i]
            costs = [acc + (b if b > a else a) for acc, b in zip(costs, hi)]
        least = min(costs)
        if least < bound:
            bound = least
            result = least, i, costs.index(least)
    return result


def recipe(index):
    return index + (index >= 20)


def fit(boxes):
    totals = [0] * 25
    for box in boxes:
        for i, value in enumerate(peak([loss for _, loss, _ in box], 0)):
            totals[i] += value
    method = totals.index(min(totals))
    tree = [(99, 0)] * 7
    tree[0] = (99, method)
    best = totals[method]
    trace = [f"boxes={len(boxes)} rows={sum(map(len, boxes))} "
             f"single={recipe(method)} score={best}"]
    for node, name in enumerate(("root", "left", "right")):
        active, fixed = [], 0
        for box in boxes:
            rows, floor = [], 0
            for x, loss, fee in box:
                i, already_paid = leaf(tree, x)
                if i == node:
                    probed = tuple(value + fee for value in loss)
                    rows.append((x, probed if already_paid else loss, probed))
                else:
                    floor = max(floor, loss[tree[i][1]] + (fee if already_paid else 0))
            if rows:
                active.append((floor, rows))
            else:
                fixed += floor
        before, choice = best, None
        for f in range(21):
            cuts = {x[f] for _, rows in active for x, _, _ in rows if x[f] < 64}
            for cut in sorted(cuts):
                match = split(active, fixed, f, cut, best)
                if match:
                    best, lo, hi = match
                    choice = f, cut, lo, hi
        detail = "unchanged"
        if choice:
            f, cut, lo, hi = choice
            tree[node] = (f, cut)
            tree[2 * node + 1] = (99, lo)
            tree[2 * node + 2] = (99, hi)
            detail = f"x[{f}]<={cut} methods={recipe(lo)},{recipe(hi)}"
        if score(boxes, tree) != best:
            raise AssertionError("grouped score differs from direct replay")
        trace.append(f"{name} {detail} score={best} gain={before-best}")
    code = "94" + "".join(f"{op:02d}{recipe(arg) if op == 99 else arg:02d}"
                          for op, arg in tree)
    return code, trace


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: python3 -B reference94.py [pairs.txt]")
    memory, progress = fit(load(Path(sys.argv[1]) if len(sys.argv) == 2 else DEFAULT))
    print(*progress, sep="\n", file=sys.stderr)
    print(memory)
