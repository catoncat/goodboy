"""Enumerate all cam and fixture applications on the five-jaw chuck."""

from collections import deque
from pathlib import Path
import subprocess
import tempfile
import sys


def applications(state):
    # An integer holds the raised jaws, A in bit zero. A lock is terminal.
    if isinstance(state, str):
        return
    for i, left in enumerate("ABCDE"):
        j = (i + 1) % 5
        pair = (1 << i) | (1 << j)
        raised = state & pair
        if raised in (0, pair):
            action = "Lower" if raised else "Raise"
            yield action + left + "ABCDE"[j], state ^ pair
    if state == 0b00001:
        yield "LockSolo", "solo"
    if state == 0b01001:
        yield "LockBridge", "bridge"


def graph():
    todo = deque([0])
    paths = {0: ()}
    edges = []
    while todo:
        source = todo.popleft()
        for rule, target in applications(source):
            edges.append((source, rule, target))
            if target not in paths:
                paths[target] = paths[source] + (rule,)
                todo.append(target)
    return paths, edges


def main():
    paths, edges = graph()
    # Check the independently predicted graph only after exploring it.
    assert set(paths) == {m for m in range(32) if m.bit_count() % 2 == 0} | {"bridge"}
    assert (len(paths), len(edges)) == (17, 41)
    print(f"{len(paths)} states, {len(edges)} applications")
    for fixture in ("solo", "bridge"):
        print(fixture, " -> ".join(paths[fixture]) if fixture in paths else "unreachable")
    folder = Path(__file__).resolve().parent
    gb = Path(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy").resolve()
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "run"
        for file in ("wide_stock", "shared_premise", "same_bin", "company", "chuck"):
            subprocess.run([gb, "build", exe, folder / (file + ".boy")], check=True)
            output = subprocess.check_output([exe], text=True)
            print(output, end="")
    groups = list(map(int, output.splitlines()[-1].split()))
    assert len(groups) == 12 and set(groups) == {0, 1}
    # Reconstruct the learned transition system independently, including
    # the terminal fixtures. Each projected take must be affordable.
    def project(addresses):
        ones = sum(groups[i] for i in addresses)
        return len(addresses) - ones, ones

    def positions(mask):
        return [2*i + (mask >> i & 1) for i in range(5)]

    moves = []
    for i in range(5):
        off = [2*i, 2*((i+1)%5)]
        on = [c+1 for c in off]
        moves.extend([(off, on), (on, off)])
    moves.extend([(positions(1), [10]), (positions(9), [11])])
    opening = project(positions(0))
    reached, todo = {opening}, [opening]
    while todo:
        state = todo.pop()
        for take, put in moves:
            left = tuple(a-b for a,b in zip(state, project(take)))
            if min(left) < 0:
                continue
            assert put != [10], "projection admits the forbidden lock"
            nxt = tuple(a+b for a,b in zip(left, project(put)))
            if nxt not in reached:
                reached.add(nxt)
                todo.append(nxt)
    exact = {project(positions(m)) if isinstance(m, int) else project([11]) for m in paths}
    assert exact <= reached and len(reached) == 4
    print("independent closure", sorted(reached))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    main()
