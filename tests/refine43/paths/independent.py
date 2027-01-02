"""Cold minimax over complete physical possibilities, with no Goodboy code."""
from collections import defaultdict
from functools import lru_cache
from runpy import run_path


def world_rules(family, case, budget, judge):
    """Return physical starts in model.boy order, a goal and a one-world step."""
    if family == 'sealed1':
        packed, _, read, settle, layout = case
        starts = [(tuple(packed[j:j+4]), budget) for j in range(0, len(packed), 4)]
        costs = [int(read)]*3 + [1]*3 + [int(settle)]*3
        move = run_path(str(judge))['move']

        def done(state):
            return tuple(sorted(state[0])) == state[0]

        def transition(state, button):
            row, left = state
            cmd = int(layout[button])
            if costs[cmd] <= left:
                reply, after = move(row, cmd)
                return reply or '', (after, left-costs[cmd])

    elif family == 'sealed2':
        n, gate, rest, _ = map(int, case)
        starts = [(p, step, 0, False, budget) for step in (1, 2) for p in range(n)]

        def done(state):
            return state[1] == 0

        def transition(state, button):
            pos, speed, second, cooling, left = state
            duration = 1 + int(button == 4)
            if duration > left or (button == 1 and cooling):
                return None
            if button == 1 and pos == (gate if second else 0):
                pos = speed = 0
            reply = ''
            if button == 3:
                reply = 'east' if 2*pos < n else 'west'
            elif button == 4:
                reply = 'local' if speed == 1 else 'express'
            if button >= 3 and not speed:
                reply = 'parked'
            return reply, ((pos + speed*duration) % n, speed, second ^ (button == 2),
                           bool(rest and button == 1), left-duration)

    elif family == 'sealed3':
        mode, _, layout = case
        helpers = run_path(str(judge))
        starts = helpers['starts'](mode, budget)
        commands = helpers['ORDER'][layout]
        effect = helpers['effect']

        def done(state):
            return state[1] == 0

        def transition(state, button):
            return effect(mode, commands[button], state)

    else:
        raise ValueError(family)
    return starts, done, transition


def cold(family, case, mask, budget, judge):
    starts, done, transition = world_rules(family, case, budget, judge)
    actions = tuple(i for i, bit in enumerate(mask) if bit == '1')
    step = lru_cache(None)(transition)

    @lru_cache(None)
    def split(worlds, a):
        groups = defaultdict(set)
        for state in worlds:
            result = step(state, a)
            if result is None:
                return None
            reply, after = result
            groups[reply].add(after)
        assert '' not in groups or len(groups) == 1
        return {reply: frozenset(states) for reply, states in groups.items()}

    @lru_cache(None)
    def solve(worlds):
        # Keep separate amounts of private time even for matching physical states.
        if all(map(done, worlds)):
            return 0, None
        best, pick = 65, None
        for a in actions:
            groups = split(worlds, a)
            if not groups:
                continue
            ask = int('' not in groups)
            if ask >= best:
                continue
            worst = 0
            for child in groups.values():
                worst = max(worst, ask + solve(child)[0])
                if worst >= best:
                    break
            if worst < best:
                best, pick = worst, a
                if not best:
                    break
        return best, pick

    full = frozenset(starts)
    score = solve(full)[0]
    paths = []
    try:
        if score == 65:
            return len(starts), score, ()
        counts = []
        for state in starts:
            worlds, asked, word = full, 0, []
            while True:
                q, button = solve(worlds)
                assert q < 65 and state in worlds
                if button is None:
                    assert done(state)
                    break
                word.append(button)
                reply, state = step(state, button)
                asked += bool(reply)
                worlds = split(worlds, button)[reply]
            paths.append(tuple(word))
            counts.append(asked)
        assert max(counts) == score
        return len(starts), score, tuple(paths)
    finally:
        solve.cache_clear()
        split.cache_clear()
        step.cache_clear()
