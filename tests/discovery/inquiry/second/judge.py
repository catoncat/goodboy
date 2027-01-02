#!/usr/bin/env python3
"""Run with a directory containing the seven combined native programs."""
import os
from functools import lru_cache
from itertools import product
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time


# Each rule returns a set of replies, or None when the caller cannot ask.
def dial(stride, initial, tick, shutter):
    position = initial
    for _ in range(tick):
        position = (position + stride) % 5
    if shutter and position == 0:
        return None
    return {(position + step) % 5 for step in (-1, 0, 1)}


def freight(crates, carts):
    small, extra = divmod(crates, carts)
    loads = {small, small + int(extra > 0)}
    return loads if min(loads) >= 1 and max(loads) <= 3 else None


def courtyard(col, row, closure):
    horizontal = set(range(row * 4, row * 4 + 4))
    vertical = set(range(col, 12, 4))
    if closure in horizontal & vertical:
        return None
    return (horizontal | vertical) - {closure}


def readout(reading, lost):
    lamps = list(format(reading, '04b'))
    lamps.pop(3 - lost)
    exact = int(''.join(lamps), 2)
    return {exact ^ error for error in (0, 1, 2, 4)}


def detent(target, probe):
    if probe == target:
        return {2, 3, 4}
    if probe == (target - 1) % 11:
        return {4, 5}
    if probe == (target + 1) % 11:
        return {1, 2}
    return None


def overtones(x, y, base, a, b):
    free = [0, 1, 2]
    for step in [base] + [x] * a + [y] * b:
        free = free[step:] + free[:step]
    return set(free[1:])


def cases():
    for name, shutter in [('dial_guarded', True), ('dial_open', False)]:
        yield (name, product(range(1, 5), range(1, 4)), product(range(5)),
               range(5), lambda x, y, t, closed=shutter: dial(x, y, t, closed))
    yield ('freight', product(range(3, 15)), product(range(1, 11)), range(1, 4), freight)
    yield ('courtyard', product(range(4), range(3)), product(range(12)), range(12), courtyard)
    yield ('readout', product(range(2, 14)), product(range(4)), range(8), readout)
    yield ('detent', product(range(11)), product(range(11)), range(1, 6), detent)
    yield ('overtones', product(range(3), repeat=3), product(range(3), repeat=2),
           range(3), overtones)


def relation(early, late, answers, rule):
    legal = {}
    for e, t in product(early, late):
        choices = rule(*e, *t)
        if choices is not None:
            if not choices or not choices.issubset(answers):
                raise ValueError(f'invalid reference choices for {e}, {t}')
            legal[e, t] = choices
    if {e for e, t in legal} != set(early) or {t for e, t in legal} != set(late):
        raise ValueError('unused input tuple')
    return legal


def supports(early, late, answers, legal):
    """Enumerate the histories served by possible receiver functions."""
    masks = {(1 << len(early)) - 1}
    for t in late:
        column = {sum(1 << i for i, e in enumerate(early)
                      if (e, t) not in legal or a in legal[e, t]) for a in answers}
        masks = {m & c for m in masks for c in column} - {0}
    return masks


def size(mask):
    return bin(mask).count('1')


def minimum(n, masks):
    # One symbol can cover any subset of a support. Pick the first uncovered
    # history and try every receiver covering it, removing all it can serve.
    width = max(map(size, masks))
    by_bit = {1 << i: [m for m in masks if m & (1 << i)] for i in range(n)}

    @lru_cache(None)
    def solve(left):
        if not left:
            return 0
        floor = (size(left) + width - 1) // width
        best = size(left)  # Every individual history is feasible.
        cover = {m & left for m in by_bit[left & -left]}
        for part in sorted(cover, key=lambda m: (-size(m), m)):
            best = min(best, 1 + solve(left ^ part))
            if best == floor:
                break
        return best

    return solve((1 << n) - 1)


class Invalid(Exception):
    pass


def run(path, data):
    # Bound both time and bytes, including output without a newline. Pump
    # stdin and stdout together so a full pipe in either direction is safe.
    deadline = time.monotonic() + 3.0
    limit = 65536
    output = bytearray()
    with subprocess.Popen([str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, bufsize=0, start_new_session=True) as p:
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise Invalid('timeout')
                ready, writable, _ = select.select([p.stdout], [p.stdin] if data else [],
                                                   [], remaining)
                if writable:
                    data = data[os.write(p.stdin.fileno(), data[:512]):]
                    if not data:
                        p.stdin.close()
                if ready:
                    block = os.read(p.stdout.fileno(), 8192)
                    if not block:
                        break
                    output.extend(block)
                    if len(output) > limit:
                        raise Invalid('excessive output')
            if data:
                raise Invalid('closed output before consuming the input')
            status = p.wait(timeout=max(0, deadline - time.monotonic()))
            if status:
                raise Invalid(f'exit status {status}')
        except BaseException:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
    return bytes(output)


PAIR = re.compile(rb'[ \t]*([+-]?[0-9]{1,64})[ \t]+([+-]?[0-9]{1,64})[ \t]*\r?')


def check(path, legal):
    # Repeat each pair in a different order in the same stream.
    queries = list(legal) + sorted(legal, key=lambda pair: pair[::-1], reverse=True)
    data = ''.join(' '.join(map(str, e + t)) + '\n' for e, t in queries).encode('ascii')
    rows = run(path, data).split(b'\n')
    if rows[-1] == b'':
        rows.pop()
    if len(rows) != len(queries):
        raise Invalid(f'expected {len(queries)} lines, received {len(rows)}')
    sent, received = {}, {}
    for i, ((e, t), row) in enumerate(zip(queries, rows), 1):
        match = PAIR.fullmatch(row)
        if match is None:
            raise Invalid(f'line {i} must contain two decimal integers')
        symbol, reply = map(int, match.groups())
        if reply not in legal[e, t]:
            raise Invalid(f'line {i} has an inadmissible answer for {e}, {t}')
        if sent.setdefault(e, symbol) != symbol:
            raise Invalid(f'line {i} changes the symbol for {e}')
        if received.setdefault((symbol, t), reply) != reply:
            raise Invalid(f'line {i} changes the answer for the same symbol and late tuple {t}')
    return len(set(sent.values()))


def main():
    if len(sys.argv) != 2:
        sys.exit('usage: judge.py EXECUTABLE_DIRECTORY')
    root = Path(sys.argv[1]).absolute()
    failed = False
    for name, e, t, answers, rule in cases():
        early, late = list(e), list(t)
        legal = relation(early, late, answers, rule)
        optimum = minimum(len(early), supports(early, late, answers, legal))
        try:
            count = check(root / name, legal)
        except (OSError, Invalid, subprocess.TimeoutExpired) as exc:
            print(f'{name} FAIL {exc}', file=sys.stderr)
            failed = True
        else:
            print(f'{name} legal={len(legal)} symbols={count} optimum={optimum}')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
