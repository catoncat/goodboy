"""Compare every edit to an unbounded batch model using dated dispatch lots."""
from collections import Counter
from pathlib import Path
from random import Random
import subprocess
import sys

MASK = (1 << 32) - 1
HAND = ["U", "A 7", "A 0", "A 1", "R 1 3", "U", "A 44"]
HAND_BILLS = [0, 0, 51, 71, 91, 71, 71, 129]


def replay(days):
    # Keep total inventory and separate trips. No clean balance or running age.
    stock, unwashed, trips, total = 10, 2, [(1, 3)], 0
    for date, word in enumerate(days, 1):
        if word & 1:
            unwashed += sum(qty for _, qty in trips)
            trips.clear()
        if word & 2:
            total += 2 * unwashed
            unwashed = 0
        stock += word >> 5
        if word & 4:
            available = stock - unwashed - sum(qty for _, qty in trips)
            assert available >= 0
            total += date + available * (3 + ((word >> 3) & 3))
            if available:
                trips.append((date, available))
        total += 2 * unwashed
        total += sum((date - start + 1) * qty for start, qty in trips)
    return total


def commands():
    yield from HAND
    yield from ["U"] * 4
    # At day two both histories cost 71, but keeping the crates out costs
    # another 30 on day three. Restore, pop the suffix, then branch again.
    yield from ["A 7", "A 0", "A 0", "R 1 3", "R 1 0", "R 1 3", "U",
                "A 0", "U", "U", "U", "A 0", "A 7", "U", "U"]

    # Exhaust ordered pairs of all flag/zone combinations. Keep a nonempty
    # suffix and change the second day in place, including same-value edits.
    for first in range(32):
        yield f"A {first}"
        yield "A 0"
        yield "A 39"
        for second in range(32):
            yield f"R 1 {second}"
        yield from ["U"] * 3

    # More than 2^32 crates in all. Grow across powers of two, remove a
    # large suffix, replace the new tail, and refill the vacated positions.
    for _ in range(129):
        yield f"A {MASK}"
    for i in (0, 1, 31, 32, 63, 64, 65, 127, 128):
        yield f"R {i} 0"
    yield from ["U"] * 98
    yield "R 30 19"
    for i in range(98):
        yield f"A {i * 32 + 4}"
    yield from ["U"] * 130

    rng = Random(64219)
    size = 0
    for _ in range(600):
        op = rng.choice("AARRRUU") if size else "A"
        word = rng.choice([0, 7, MASK, rng.getrandbits(32), rng.randrange(256)])
        if op == "A":
            yield f"A {word}"
            size += 1
        elif op == "R":
            yield f"R {rng.randrange(size)} {word}"
        else:
            yield "U"
            size -= 1
    yield from ["U"] * (size + 1)


def expected(ops):
    days, bills = [], [0]
    wrapped = peak = 0
    for line in ops:
        op, *args = line.split()
        if op == "A":
            days.append(int(args[0]))
        elif op == "R":
            days[int(args[0])] = int(args[1])
        elif days:
            days.pop()
        value = replay(days)
        peak = max(peak, len(days))
        wrapped += value > MASK
        bills.append(value & MASK)
    assert bills[:len(HAND_BILLS)] == HAND_BILLS
    assert not days and wrapped > 0
    print(f"{len(ops)} edits {dict(Counter(x[0] for x in ops))}, "
          f"peak {peak} days, {wrapped} bills above u32")
    return list(map(str, bills))


def check(mode, flags, plan, ops, bills):
    source = Path(__file__).with_name("crates.boy")
    run = subprocess.run([sys.argv[1], "run", "--explain", *flags, str(source)],
                         input="\n".join(ops) + "\n", text=True, capture_output=True)
    print(run.stderr, end="")
    if run.returncode:
        raise SystemExit(f"{mode} exited {run.returncode} after {len(run.stdout.splitlines())} lines")
    actual = run.stdout.splitlines()
    for step, (want, got) in enumerate(zip(bills, actual)):
        if got != want:
            last = ops[step - 1] if step else "initial"
            raise SystemExit(f"{mode} step {step} ({last}): expected {want}, got {got!r}")
    if len(actual) != len(bills):
        raise SystemExit(f"{mode}: expected {len(bills)} lines, got {len(actual)}")
    if not any("edit invoice:" in line and plan in line for line in run.stderr.splitlines()):
        raise SystemExit(f"{mode}: could not confirm {plan!r}")
    print(f"{mode} PASS, {len(actual)} readings")


if __name__ == "__main__":
    ops = list(commands())
    bills = expected(ops)
    check("default", [], "ordered point updates", ops, bills)
    check("batch", ["--history=batch"], "batch replay", ops, bills)
