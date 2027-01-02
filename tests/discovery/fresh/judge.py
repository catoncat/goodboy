"""Run with python3 judge.py DIRECTORY. Each executable is named by stem."""

import argparse
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import re
import subprocess
import sys


# Each oracle yields (early inputs, late inputs, set of acceptable answers).
@lru_cache(maxsize=None)
def pack(singles, pairs, slots):
    """Try every nonempty load for the next tray, then pack the remainder."""
    if not (singles or pairs):
        return 0
    return 1 + min(
        pack(singles - a, pairs - b, slots)
        for a in range(singles + 1)
        for b in range(pairs + 1)
        if 0 < a + 2 * b <= slots
    )


def shipments(sealed):
    for singles, pairs, slots in product(range(5), range(4), range(3, 7)):
        load = (singles, pairs) if sealed else (singles + 2 * pairs, 0)
        yield (singles, pairs), (slots,), {pack(*load, slots)}


def stock_alerts():
    for stock in product(range(4), repeat=2):
        for orders in product(range(3), repeat=2):
            flags = 0
            for i, requested in enumerate(orders):
                if requested > stock[i]:
                    flags |= 1 << i
            yield stock, orders, {flags}


def scan_age():
    for stamp in range(8):
        tick = stamp
        for age in range(3):
            yield (stamp,), (tick,), {age}
            tick = (tick + 1) % 8


def spare_channel():
    channels = range(1, 5)
    for occupied in combinations(channels, 2):
        yield occupied, (), set(channels).difference(occupied)


def loading_bay():
    for door, heavy in product(range(1, 6), range(2)):
        radius = 1 if heavy else 2
        nearby = range(door - radius, door + radius + 1)
        for closed in range(7):
            yield (door, heavy), (closed,), set(range(7)).intersection(nearby) - {closed}


def focus_steps():
    for start, target, pitch in product(range(6), range(1, 5), range(2, 5)):
        position, command = start, 2
        while position + pitch <= target:
            position += pitch
            command += 1
        while position - pitch >= target:
            position -= pitch
            command -= 1
        yield (start, target), (pitch,), {command}


def counter_line():
    for queues in product(range(3), range(3), range(2)):
        for closed in range(4):
            opened = {i: n for i, n in enumerate(queues, 1) if i != closed}
            best = min(opened.values())
            yield queues, (closed,), {i for i, n in opened.items() if n == best}


def exams():
    yield "loose_trays", range(5), shipments(False)
    yield "sealed_trays", range(5), shipments(True)
    yield "stock_alerts", range(4), stock_alerts()
    yield "scan_age", range(3), scan_age()
    yield "spare_channel", range(1, 5), spare_channel()
    yield "loading_bay", range(7), loading_bay()
    yield "focus_steps", range(5), focus_steps()
    yield "counter_line", range(1, 4), counter_line()


def check(binary, domain, cases):
    rows = list(cases)
    batch = "".join(" ".join(map(str, e + l)) + "\n" for e, l, _ in rows)
    result = subprocess.run(
        [str(binary)], input=batch.encode("ascii"), stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, timeout=15, check=True,
    )
    lines = result.stdout.splitlines()
    if len(lines) != len(rows):
        raise ValueError(f"expected {len(rows)} lines, received {len(lines)}")

    symbols, decisions = {}, {}
    for (early, late, valid), line in zip(rows, lines):
        where = f"early={early} late={late}"
        if not re.fullmatch(rb"[+-]?[0-9]+[ \t]+[+-]?[0-9]+", line.strip()):
            raise ValueError(f"{where} expected two integers")
        symbol, answer = map(int, line.split())
        if symbol < 0:
            raise ValueError(f"{where} negative symbol {symbol}")
        if answer not in domain:
            raise ValueError(f"{where} answer {answer} outside domain")
        if symbols.setdefault(early, symbol) != symbol:
            raise ValueError(f"{where} symbol changed with late inputs")
        if decisions.setdefault((symbol, late), answer) != answer:
            raise ValueError(f"{where} inconsistent answer for symbol {symbol}")
        if answer not in valid:
            raise ValueError(f"{where} received {answer}, expected one of {sorted(valid)}")
    return len(rows), len(set(symbols.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory.resolve()
    failed = False
    for name, domain, cases in exams():
        try:
            count, used = check(directory / name, domain, cases)
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            print(f"FAIL {name} {error}", file=sys.stderr)
            failed = True
        else:
            print(f"PASS {name} ({count} inputs, {used} symbols)")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
