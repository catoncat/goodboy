"""Compare deletion claims and full policies with an unmerged-history oracle.

Run python3 -B judge.py BINARY. Each fresh process sees one random.boy table,
then one nonempty keep-mask per line, with the full repertoire first. A tree is
(original_action, sorted((reply, child), ...)). Zero denotes a silent edge.
The empty tuple is a successful stop. (65, None) denotes no guaranteed tree.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import json
import random
import re
import subprocess
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("run without -O")

BLOCKED = (0, 0, 0)
NEVER = (65, None)


def examples():
    # Both worlds require the same first probe. On the second reply only,
    # deleting fill 3 changes it to fill 4, with no change to root or cost.
    table = []
    for state in range(2):
        probe = (state, 1, 1 + state)
        table.append([probe] + [(2, 1, 0) if i // 2 == state else BLOCKED
                                for i in range(4)] + [probe])
    yield "tie-after-reply", 2, 2, table + [[BLOCKED] * 6], 'a"'

    # The only initial action is 0. Deleting 1 forces two binary questions
    # instead of one four-way question, but retains the same initial action.
    table = [[BLOCKED] * 8 for _ in range(9)]
    for i in range(4):
        table[i][0] = (i + 4, 1, 0)
        table[i + 4][1:4] = [(i + 4, 1, 1 + x) for x in (i, i % 2, i // 2)]
        table[i + 4][i + 4] = (8, 1, 0)
    yield "same-start-different-cost", 4, 4, table, "港"

    # Taking the tighter residual budget after a merge makes action 1 late.
    yield "silent-tie", 2, 3, [
        [(2, 1, 0)] + [BLOCKED] * 3, [(2, 2, 0)] + [BLOCKED] * 3,
        [BLOCKED, (3, 2, 0), (3, 1, 0), (3, 1, 0)], [BLOCKED] * 4], "q"

    # Repeated and distinct replies all share an identical continuation.
    yield "answer-alias", 3, 2, [
        [(3, 1, k), BLOCKED, BLOCKED] for k in (4, 4, 1)
    ] + [[BLOCKED, (4, 1, 0), (4, 1, 0)], [BLOCKED] * 3], "x || answer == "

    # A mixed silent/observable operation is unusable, even at the goal.
    yield "mixed", 2, 4, [
        [(2, 1, 0), (0, 1, 1), (2, 1, 0), BLOCKED],
        [(2, 1, 1), (1, 1, 1), BLOCKED, (2, 1, 0)], [BLOCKED] * 4], "n"

    # The lowest-numbered action can be a silent delay, even at depth 64.
    yield "delay", 1, 64, [[(0, 1, 0), (1, 1, 0)], [BLOCKED] * 2], "delay-"
    yield "already-done", 1, 0, [[BLOCKED] * 3], "z"
    yield "out-of-time", 1, 0, [[(1, 1, 0)] * 3, [BLOCKED] * 3], "stale"

    # The already-finished world still has to take the common next action.
    yield "move-away", 2, 3, [
        [(3, 1, 0), BLOCKED, (3, 1, 0)], [(2, 1, 0), BLOCKED, BLOCKED],
        [BLOCKED, (3, 1, 0), BLOCKED], [BLOCKED, (0, 1, 0), (3, 1, 0)]], "go"


def cases(count=320):
    fixed = list(examples())
    yield from fixed
    rng = random.Random(453127)
    for i in range(count - len(fixed)):
        size = rng.randint(4, 10)
        n = rng.randint(2, min(size - 1, 5))
        m = rng.choice([3, 4, 4, 5, 5, 6, 7, 8, 9])
        ticks = rng.randint(2, 7)
        table = []
        for s in range(size):
            row = []
            for a in range(m):
                dest = rng.randrange(size)
                dt = rng.choice((0, 1, 1, 1, 2, 2, 3))
                reply = rng.choice((0, 0, 0, 0, 1, 2, 3))
                if a == 0:
                    reply, dt = 1 + s % (2 + i % 3), rng.randint(1, 2)
                    if i % 3:
                        dest = s
                elif a == 1 and i % 4 == 0:
                    reply, dest, dt = 0, s, 1
                elif a == 1 and i % 4 == 2:
                    dest, dt, reply = s, 1, 1 + s // 2
                elif a >= 2 and i % 5 == 0:
                    dest, dt, reply = size - 1, int(s % (m - 2) == a - 2), 0
                elif i % 5 == 1 and a == 2:
                    dest, dt, reply = min(s + 1, size - 1), 1, 0
                elif i % 5 == 3 and a == m - 1:
                    row.append(row[a - 1])
                    continue
                row.append((dest, dt, reply))
            table.append(row)
        order = list(range(m))
        rng.shuffle(order)
        table = [[row[a] for a in order] for row in table]
        yield f"random-{i}", n, ticks, table, rng.choice(["q", "港", 'c"d', "ab\\", "Ω:"])


def masks(width):
    full = (1 << width) - 1
    yield "1" * width
    if width <= 5:
        keep = set(range(1, full))
    else:
        keep = set()
        for i in range(width):
            bit = 1 << i
            keep.update((full ^ bit, bit, full ^ bit ^ (1 << ((i + 1) % width))))
        alternating = sum(1 << i for i in range(0, width, 2))
        keep.update((alternating, full ^ alternating))
    for mask in sorted(keep, reverse=True):
        yield "".join("1" if mask & (1 << a) else "0" for a in range(width))


def oracle(n, ticks, table, mask):
    # Re-solve every subset from scratch. Never renumber actions or merge
    # worlds, even if they have reached the same state at different times.
    legal = tuple(a for a, bit in enumerate(mask) if bit == "1")
    goal = len(table) - 1

    @lru_cache(None)
    def visit(history):
        if all(s == goal for s, _ in history):
            return 0, ()
        if any(left == 0 for _, left in history):
            return NEVER
        best, tree = NEVER
        for a in legal:
            parts = defaultdict(list)
            for s, left in history:
                dest, cost, reply = table[s][a]
                if cost == 0 or cost > left:
                    break
                parts[reply].append((dest, left - cost))
            else:
                if 0 in parts and len(parts) > 1:
                    continue
                branches = []
                worst = 0
                for answer, members in sorted(parts.items()):
                    extra, suffix = visit(tuple(members))
                    worst = max(worst, extra + int(answer != 0))
                    if worst >= best:
                        break
                    branches.append((answer, suffix))
                else:
                    best, tree = worst, (a, tuple(branches))
                    if best == 0:
                        break
        return best, tree

    result = visit(tuple((i, ticks) for i in range(n)))
    visit.cache_clear()
    return result


def used(tree):
    if not tree:
        return set()
    return {tree[0]}.union(*(used(child) for _, child in tree[1]))


def decode(lines, label, ticks):
    """Decode the emitted subset, including an OR of equal-tail replies."""
    match = re.fullmatch(r"// Goodboy plan\. Worst observations (\d+), deadline (\d+)\.", lines[0])
    assert match and int(match[2]) == ticks, lines[:2]
    assert lines[1] == "fn main() -> int {" and lines[-1] == "}"
    i = 2

    def number(key):
        assert key.startswith(label) and re.fullmatch("[0-9]", key[len(label):]), key
        return int(key[len(label):])

    def read():
        nonlocal i
        line = lines[i]
        i += 1
        assert line.startswith('print("') and line.endswith('");'), line
        op = json.loads(line[6:-2])
        if op == "done":
            assert lines[i] == "return 0;"
            i += 1
            return 0, ()
        kind, key = op.split(" ", 1)
        a = number(key)
        if kind == "do":
            cost, suffix = read()
            return cost, (a, ((0, suffix),))
        assert kind == "ask"
        assert lines[i:i+2] == ["let answer = read_line();", "if eof() { return 2; }"]
        i += 2
        parts = {}
        worst = 0
        while lines[i].startswith("if answer == "):
            tail = lines[i][len("if answer == "):]
            answers = []
            while True:
                key, end = json.JSONDecoder().raw_decode(tail)
                answers.append(number(key))
                if tail[end:] == " {":
                    break
                assert tail[end:].startswith(" || answer == ")
                tail = tail[end + len(" || answer == "):]
            i += 1
            cost, suffix = read()
            assert lines[i] == "}"
            i += 1
            worst = max(worst, 1 + cost)
            for value in answers:
                assert value and value not in parts
                parts[value] = suffix
        assert parts and lines[i] == "return 2;"
        i += 1
        return worst, (a, tuple(sorted(parts.items())))

    result = read()
    assert i == len(lines) - 1 and result[0] == int(match[1])
    return result


def results(binary, args, keep):
    proc = subprocess.run([binary, *args], text=True, input="".join(k + "\n" for k in keep),
                          capture_output=True, timeout=30)
    assert proc.returncode == 0, (args, proc.returncode, proc.stderr[:400])
    lines = iter(proc.stdout.splitlines())
    for mask in keep:
        header = next(lines, None)
        assert header in ("@@ 0", "@@ 1"), (mask, header)
        body = []
        for line in lines:
            if line in ("=== 0", "=== 3"):
                assert bool(body) == (line == "=== 0"), (mask, line)
                break
            body.append(line.strip())
        else:
            raise AssertionError(("missing terminator", mask))
        yield header == "@@ 1", body
    assert next(lines, None) is None, "unclaimed output"


def main(binary):
    stats = Counter()
    for name, n, ticks, table, label in cases():
        width = len(table[0])
        raw = "".join(str(x) for row in table for entry in row for x in entry)
        args = [str(n), str(width), str(ticks), str(len(table) - 1), raw, label]
        keep = list(masks(width))
        stats["cases"] += 1
        for j, (claim, body) in enumerate(results(binary, args, keep)):
            mask = keep[j]
            expected = oracle(n, ticks, table, mask)
            actual = decode(body, label, ticks) if body else NEVER
            if j == 0:
                baseline = expected
                support = used(baseline[1])
                stats["original_unsolved" if baseline == NEVER else "original_feasible"] += 1
            same = expected == baseline
            assert same == all(mask[a] == "1" for a in support), (name, mask, support)
            assert actual == expected and claim == same, (name, args, mask, claim, same, actual, expected)
            stats["policies"] += 1
            if j == 0:
                continue
            stats["single" if mask.count("0") == 1 else "multiple"] += 1
            stats["same" if same else "different"] += 1
            if not same and expected == NEVER:
                stats["became_unsolved"] += 1
            if not same and expected[1] and baseline[1]:
                cost = expected[0] == baseline[0]
                root = expected[1][0] == baseline[1][0]
                stats["same_cost_only_test_fails"] += int(cost)
                stats["same_root_only_test_fails"] += int(root)
                stats["both_tests_fail"] += int(cost and root)
    assert stats["both_tests_fail"] and stats["original_unsolved"] and stats["became_unsolved"]
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B judge.py BINARY")
    main(Path(sys.argv[1]).resolve())
