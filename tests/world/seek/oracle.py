"""Exhaustive immutable-state judge for market.boy. No compiler metadata or pruning."""
from collections import Counter
from fractions import Fraction

MAX = 2**32 - 1
NAMES = ["", "", "Spill", "Buy", "Claim", "Sort", "Exchange", "Pair",
         "Collect", "Snack", "Reserve", "Discard", "Mark"]
# Each actor occupies one ten-entry row in our test representation.
G, S, F, B, R, C, E = range(7)


def initial(k):
    state = []
    for i in range(4):
        state.extend(((k // 2 + i * 2) % 3, (k // 3 + i) % 2, (k // 5 + i * 3) % 4,
                      (k // 7 + i) % 3, 0, MAX - 1))
        state.extend(int((k + 3*i + 2*j) % 5 == 4) for j in range(4))
    return tuple(state)


def actions(i, tick):
    ring = [(i + off) % 4 for off in (1, -1, 2)]
    start = (tick + i) % 3
    peers = ring[start:] + ring[:start]
    a = i * 10
    for op in range(2, 12):
        for j in peers if op in (2, 3, 4, 6, 8, 10) else [i]:
            b = j * 10
            fwd, rev = a+E+j, b+E+i
            # Explicit consumption, production, and positive/zero predicates.
            table = {
                2: (31, [a+G,b+F], [b+G,a+C,a+C], [], []),
                3: (0, [a+G,b+F], [b+G,a+B,fwd], [], []),
                4: (0, [rev], [a+B], [rev], []),
                5: (0, [a+F], [a+B], [], []),
                6: (0, [a+B,b+S], [a+S,rev,a+F], [], []),
                7: (17, [a+B,a+B], [a+R], [], []),
                8: (27, [b+F,a+B], [a+R], [fwd,a+S], []),
                9: (8, [a+B], [a+R], [], []),
                10: (4, [a+S], [b+S,a+R], [], [b+G]),
                11: (4, [], [a+R], [], []),
            }
            if op == 5 and tick % 2 == 0:
                continue
            worth, take, give, pos, zero = table[op]
            read = set(take + give + pos + zero)
            write = set(take + give)
            yield op, j, worth, take, give, pos, zero, read, write


def apply(state, act):
    _, _, _, take, give, pos, zero, _, _ = act
    if any(state[c] == 0 for c in pos) or any(state[c] for c in zero):
        return
    nxt = list(state)
    for c in take:
        nxt[c] -= 1
        if nxt[c] < 0:
            return
    for c in give:
        nxt[c] += 1
        if nxt[c] > MAX:
            return
    return tuple(nxt)


def price(state, actor, act, weighted):
    if not weighted:
        return 1
    op, peer = act[:2]
    # Cost expressions are evaluated immediately before each step.
    cell = {3: 10*peer+S, 4: 10*actor+F, 7: 10*actor+B,
            8: 10*peer+G, 10: 10*actor+G}.get(op)
    if cell is not None:
        act[-2].add(cell)
        return 1 + state[cell]
    return 2 if op == 11 else 1


def best_plan(state, actor, tick, counts, weighted):
    options = list(actions(actor, tick))
    # Enumerate every legal plan once, including all losing and dominated paths.
    layer = [(state, (), 0)]
    best = None
    for size in (1, 2, 3):
        following = []
        for source, path, spent in layer:
            for act in options:
                if size == 3 and not act[2]:
                    continue
                counts["oracle_extensions"] += 1
                result = apply(source, act)
                if result is None:
                    continue
                steps = path + (act,)
                cost = spent + price(source, actor, act, weighted)
                if act[2]:
                    counts["feasible"] += 1
                    score = (Fraction(act[2], cost), -size)
                    if best is None or score > best[0]:
                        best = (score, steps, cost)
                else:
                    following.append((result, steps, cost))
        layer = following
    return best[1:]


def require(where, actual, expected):
    if actual != expected:
        raise AssertionError(f"{where} expected {expected}, got {actual}")


def judge(output, weighted=False, refresh=False):
    lines = iter(output.splitlines())
    for rule, name in enumerate(NAMES):
        require("step_name", next(lines).strip(), f"{rule} {name}".strip())
    counts = Counter()
    def row(prefix):
        line = next(lines).split()
        require("record type", line[0], prefix)
        return list(map(int, line[1:]))
    for k in range(48):
        state, rev = initial(k), 1
        for tick in (k % 3, k % 3 + 1, k % 3 + 2, MAX):
            context = f"seed {k} tick {tick}"
            stats = row("T")
            traces = [row("S") for _ in range(4)]
            opening = state
            dirty = set()
            commits = 0
            for i, trace in enumerate(traces):
                path, cost = best_plan(opening, i, tick, counts, weighted)
                stale = bool(path[0][-2] & dirty)
                revised = stale and refresh
                if revised:
                    counts["revised"] += 1
                    path, cost = best_plan(state, i, tick, counts, weighted)
                act, goal = path[0], path[-1]
                if not len(path) <= trace[0] <= 10000 * (1 + revised):
                    raise AssertionError(f"{context} actor {i} bad trial count {trace}")
                require(f"{context} actor {i} witness", trace[1:],
                        [0, len(path), act[0], act[1], goal[0], goal[2], cost, int(revised)])
                counts["tried"] += trace[0]
                counts["max_tried"] = max(counts["max_tried"], trace[0])
                counts[f"length{len(path)}"] += 1
                counts["actors"] += 1
                if len({a[1] for a in path if a[1] != i}) > 1:
                    counts["multiple_peers"] += 1
                if stale and not refresh:
                    counts["conflicts"] += 1
                    continue
                after = apply(state if revised else opening, act)
                writes = act[-1]
                if revised and len(path) > 1 and all(
                        c in dirty and after[c] == opening[c] for c in writes):
                    counts["conflicts"] += 1
                    continue
                dirty.update(writes)
                changed = list(state)
                for c in writes:
                    changed[c] = after[c]
                state = tuple(changed)
                journal = row("R")
                require(f"{context} revision", journal[:5], [i, act[0], tick, len(writes), rev])
                require(f"{context} all cells after actor {i}", journal[5:], list(state))
                for col in (G, S):
                    require(f"{context} ledger {col}", sum(journal[5+col::10]), sum(initial(k)[col::10]))
                rev += 1
                commits += 1
                counts["commits"] += 1
            require(context, stats, [k, tick, commits, 4-commits, 0, 0])
    require("extra output", next(lines, None), None)
    return dict(counts)


def run(compiler, directory):
    from pathlib import Path
    from subprocess import check_output, check_call

    source = Path(__file__).with_name('market.boy').read_text()
    text = source
    for name, expr in (("Buy", "salt[target] + 1u"), ("Claim", "fruit[self] + 1u"),
                       ("Pair", "box[self] + 1u"), ("Collect", "gold[target] + 1u"),
                       ("Reserve", "gold[self] + 1u"), ("Discard", "2u")):
        colon = text.index(":", text.index("        " + name))
        text = text[:colon] + " cost " + expr + text[colon:]
    for mode, program in (("unit", source), ("weighted", text),
                          ("retry", text.replace("advance(a, tick)", "settle(a, tick)"))):
        executable = Path(directory) / "market"
        path = executable.with_suffix(".boy")
        path.write_text(program)
        check_call([compiler, "release", executable, path])
        result = judge(check_output([executable], text=True), mode != "unit", mode == "retry")
        print("ok  exhaustive market", mode, result)


if __name__ == "__main__":
    import sys
    run(*sys.argv[1:])
