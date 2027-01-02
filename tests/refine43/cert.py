"""Exhaust the small certificates, including native policies at every point.

Run python3 -B tests/refine43/cert.py at the kit root. random.boy uses the
deadline only for problem(). Rebinding that argument therefore leaves every
transition unchanged, an assumption not justified for arbitrary models.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess
import tempfile

from judge import NEVER, cases, decode, oracle, results, used


def method(card, x):
    slot = 0
    while slot < 7:
        i = 2 + 4 * slot
        feature, arg = int(card[i:i+2]), int(card[i+2:i+4])
        if feature == 99:
            assert arg in range(26) and arg != 20
            return arg
        slot = 2 * slot + 1 + int(x[feature] > arg)
    raise AssertionError("memory lacks a reachable leaf")


def duration(n, table, policy):
    # Compute the actual time on each trajectory. Never add maxima from
    # incompatible hidden worlds, or use the count of observations as time.
    if policy == NEVER:
        return 0
    worst = 0
    for s in range(n):
        elapsed = 0
        tree = policy[1]
        while tree:
            action, children = tree
            s, cost, answer = table[s][action]
            assert cost > 0
            elapsed += cost
            tree = dict(children)[answer]
        assert s == len(table) - 1
        worst = max(worst, elapsed)
    return worst


def row(args, masks, reference, report, binary):
    n, width, limit, end, _, label = args
    for start in range(0, len(masks), 64):
        batch = masks[start:start+64]
        for j, (claimed, body) in enumerate(results(binary, args, batch)):
            mask = batch[j]
            expected = reference[mask]
            got = decode(body, label, int(limit)) if body else NEVER
            assert got == expected and claimed == (expected == reference["1" * int(width)]), (
                args, mask, claimed, expected, got)
            report["native_trees"] += 1


def check(case, challenge, binary, card, stats):
    name, n, horizon, table, label = case
    width, end = len(table[0]), len(table) - 1
    raw = "".join(str(v) for moves in table for cell in moves for v in cell)
    args = [str(n), str(width), str(horizon), str(end), raw, label]
    text = subprocess.check_output([challenge, *args], text=True, input=card+"\n", timeout=20)
    box, pair = [line.split() for line in text.splitlines()]
    tag, score, full, deadline, keep, lo, tries, rejected, unknown = box
    lo, tries, rejected = int(lo), int(tries), int(rejected)
    assert tag == "box" and full == "1" * width and int(deadline) == horizon, (name, box)
    assert len(keep) == width and set(keep) <= {"0", "1"} and "1" in keep, (name, box)
    assert 0 <= lo <= horizon and unknown == "0" and 0 <= rejected <= tries, (name, box)
    base = oracle(n, horizon, table, full)
    required = used(base[1])
    kept = {a for a, bit in enumerate(keep) if bit == "1"}
    assert int(score) == base[0] and lo == duration(n, table, base), (name, box, base)
    assert kept == required or (not required and len(kept) == 1), (name, box, required)

    # A finite corner is maximal if no retained action can be removed and
    # no extra tick can be lost. Include the loose end of each outer face.
    boundary = set()
    if len(kept) > 1:
        for a in kept:
            for mask in (full, keep):
                boundary.add(mask[:a] + "0" + mask[a+1:])
    inside = ["".join(bits) for bits in product(*("1" if b == "1" else "10" for b in keep))]
    initial_goals = int(end < n)

    def choice(mask, time):
        return method(card, (n, mask.count("1"), time, initial_goals, time // (n + 1)))

    first = choice(full, horizon)
    switches = []
    for time in range(max(0, lo - 1), horizon + 1):
        masks = inside if time >= lo else sorted({keep, full})
        if time == horizon:
            masks = masks + sorted(boundary)
        reference = {}
        for mask in masks:
            expected = oracle(n, time, table, mask)
            reference[mask] = expected
            if time < lo or mask in boundary:
                assert expected != base, ("extendible", name, mask, time, box)
                stats["outer_checks"] += 1
                continue
            assert expected == base, ("tree changed", name, mask, time, box, expected, base)
            stats["inside_checks"] += 1
            after = choice(mask, time)
            if after != first:
                # Distance, fewer deletions, then restore lower action IDs.
                removed = mask.count("0")
                switches.append((removed + horizon - time, removed, -int(mask, 2), mask, time, after))
        args[2] = str(time)
        row(args, masks, reference, stats, binary)

    if switches:
        _, _, _, mask, time, after = min(switches)
        stats["switches"] += 1
    else:
        mask, time, after = keep, lo, first
        stats["no_switch"] += 1
    assert pair == ["pair", mask, str(time), str(first), str(after)], (name, box, pair, mask, time, first, after)
    stats["cases"] += 1
    stats["original_unsolved"] += int(base == NEVER)


def main():
    card = Path("evidence/practice43/final/course.mem").read_text(encoding="ascii").strip()
    assert len(card) == 30 and card.startswith("93") and card.isdigit()
    stats = Counter()
    with tempfile.TemporaryDirectory(prefix="gb-certificate-") as tmp:
        challenge, binary = Path(tmp) / "challenge", Path(tmp) / "judge"
        for app in (challenge, binary):
            subprocess.run(["sh", "tools/refine43/build.sh", app.name, app,
                            "tests/practice43/random.boy"], check=True, timeout=60)
        for case in cases():
            check(case, challenge, binary, card, stats)
    assert stats["native_trees"] == stats["inside_checks"] + stats["outer_checks"]
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    main()
