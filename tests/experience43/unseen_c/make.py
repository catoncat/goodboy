"""Deterministic finite panels, numeric table interface only."""
from random import Random


def build_relays(r):
    # Each contact toggles one latch if two OTHER latches meet a condition.
    width = r.choice([4, 5])
    actions = []
    while len(actions) < width + 2:
        toggle, u, v = r.sample(range(width), 3)
        wiring = r.choice([1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14])
        op = []
        for bits in range(1 << width):
            code = (bits >> u & 1) * 2 + (bits >> v & 1)
            op.append(bits ^ ((wiring >> code & 1) << toggle))
        if op not in actions:
            actions.append(op)
    return actions, r.randrange(7, 12)


def build_loggers(r):
    # A unit can be flashed with one of several alarm patterns. Its resume
    # state is a prefix length. Once the pattern is seen, the alarm latches.
    alphabet = r.choice([3, 4])
    actions = [[] for _ in range(alphabet)]
    patterns = []
    while len(patterns) < 9:
        p = ''.join(str(r.randrange(alphabet)) for _ in range(r.randrange(4, 7)))
        if p in patterns:
            continue
        patterns.append(p)
        base = len(actions[0])
        for token, op in enumerate(actions):
            for i in range(len(p)):
                text = p[:i] + str(token)
                j = max(k for k in range(i + 2) if text.endswith(p[:k]))
                op.append(base + j)
            op.append(base + len(p))
    return actions, r.randrange(9, 16)


def instance(factory, seed):
    r = Random(seed)
    actions, size = factory(r)
    n = len(actions[0])
    desired = list(range(n))
    last = None
    for _ in range(size):
        a = r.choice([k for k in range(len(actions)) if k != last])
        desired = [actions[a][x] for x in desired]
        last = a
    # Rewire all displays, including the requested output, then reorder keys.
    names = r.sample(range(n), n)
    original = [names.index(i) for i in range(n)]
    r.shuffle(actions)
    tables = [names[op[i]] for op in actions for i in original]
    goal = [names[desired[i]] for i in original]
    if seed % 3 == 0:
        for i in r.sample(range(n), n // 5):
            goal[i] = n
    return ' '.join(map(str, [n, len(actions), *tables, *goal]))


RELAYS = (72400, 72401, 72402, 72403, 72404, 72405, 72408, 72409,
          72410, 72413, 72416, 72421, 72423, 72426, 72427, 72428)
LOGGERS = (91400, 91401, 91402, 91403, 91405, 91407, 91408, 91409,
           91410, 91414, 91415, 91416, 91419, 91420, 91421, 91423)


if __name__ == '__main__':
    for factory, seeds in [(build_relays, RELAYS), (build_loggers, LOGGERS)]:
        for seed in seeds:
            print(instance(factory, seed))
