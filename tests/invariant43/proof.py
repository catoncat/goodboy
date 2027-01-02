"""Check equality of ALL accepted words, including the empty word.

The two alphabets must have the same arity and fixed action order. No goal
substitution, solver code, search prior or length-16 cutoff enters this check.
"""
from collections import deque


def _parse(text):
    n, m, *cells = map(int, text.split())
    if not (2 <= n <= 64 and 2 <= m <= 12 and len(cells) == n * (m + 1)):
        raise ValueError('invalid dimensions')
    if any(not 0 <= i < n for i in cells[:-n]) or any(not 0 <= i <= n for i in cells[-n:]):
        raise ValueError('invalid state')
    moves = [cells[i:i+n] for i in range(0, n*m, n)]
    tests = [(i, v) for i, v in enumerate(cells[-n:]) if v != n]
    return n, moves, tests


def accepts(line: str, word: str) -> bool:
    """Direct per-start replay, no length limit; '_' denotes the empty word."""
    _, moves, tests = _parse(line)
    actions = [] if word == '_' else [ord(c)-97 for c in word]
    if not word or any(not 0 <= a < len(moves) for a in actions):
        raise ValueError('expected an action string, or _')
    for start, target in tests:
        for a in actions:
            start = moves[a][start]
        if start != target:
            return False
    return True


def _certificate(worlds, cap):
    # For each distinct target create a copy with that target accepting.
    # Only charge this optional path if it fits in its sub-budget.
    cost = sum(n * len({t for _, t in tests}) for n, _, tests in worlds)
    if cost > cap:
        return False, 0
    moves, yes, roots = [], [], []
    for n, actions, tests in worlds:
        by_target = {}
        for target in sorted({t for _, t in tests}):
            base = len(moves)
            by_target[target] = base
            for i in range(n):
                moves.append(tuple(base + action[i] for action in actions))
                yes.append(i == target)
        roots.append([by_target[t] + i for i, t in tests])
    if not moves:
        return True, 0

    # Colours split, never merge. A stable partition respects acceptance and
    # every successor, hence preserves membership for arbitrary suffixes.
    colour = yes
    count = 2
    while True:
        names = {}
        new = []
        for i, row in enumerate(moves):
            key = (colour[i], *(colour[v] for v in row))
            new.append(names.setdefault(key, len(names)))
        colour = new
        if len(names) == count:
            break
        count = len(names)
    a, b = (frozenset(colour[i] for i in side) for side in roots)
    if a == b:
        return True, cost

    # The two conjunctions can also be equal when one contains a logically
    # redundant condition. Try to certify each missing clause by implication
    # from a single other clause. A miss is NOT a witness against equality.
    accepting = [False] * count
    graph = [None] * count
    for i, row in enumerate(moves):
        accepting[colour[i]] = yes[i]
        graph[colour[i]] = tuple(colour[v] for v in row)
    known = set()

    def implies(p, q):
        nonlocal cost
        pending = [(p, q)]
        seen = set()
        while pending:
            left, right = pair = pending.pop()
            if left == right or pair in known or pair in seen:
                continue
            if cost == cap:
                return False
            cost += 1
            if accepting[left] and not accepting[right]:
                return False
            seen.add(pair)
            pending.extend(zip(graph[left], graph[right]))
        known.update(seen)
        return True

    for stronger, other in ((a,b), (b,a)):
        for need in sorted(other - stronger):
            for given in sorted(stronger):
                if implies(given, need):
                    break
                if cost == cap:
                    return False, cost
            else:
                return False, cost
    return True, cost


def prove(before: str, after: str, limit=60000) -> tuple[str, int]:
    """Return ('=', work), ('?', work), or (shortest differing word, work).

    Work counts registered vertices of the automata and tested product
    states, including those charged to the optional certificate. It is not
    time or a count of table accesses. A budget of zero always gives '?'.
    """
    a, b = _parse(before), _parse(after)
    if len(a[1]) != len(b[1]):
        raise ValueError('action alphabets must match')
    if not isinstance(limit, int) or limit < 0:
        raise ValueError('invalid proof budget')
    if limit == 0:
        return '?', 0
    if a == b or not (a[2] or b[2]):
        return '=', 1
    na = a[0]
    initial = bytes([i for i, _ in a[2]] + [na+i for i, _ in b[2]])
    first = bytes(t for _, t in a[2])
    last = bytes(na+t for _, t in b[2])

    def separates(state):
        return state.startswith(first) != state.endswith(last)

    if separates(initial):
        return '_', 1
    success, charged = _certificate((a, b), limit // 3)
    work = charged + 1
    if success:
        return '=', work

    # An exact fallback. The vector contains only the constrained starts.
    # Its future is a deterministic function of the vector and the word.
    # Merge only identical joint vectors and keep the first shortlex path.
    tables = [bytes(l + [na+j for j in r]).ljust(256, b'\0')
              for l,r in zip(a[1],b[1])]
    queue = deque([initial])
    parent = {initial: None}
    while queue:
        state = queue.popleft()
        for j, table in enumerate(tables):
            child = state.translate(table)
            if child in parent:
                continue
            if work == limit:
                return '?', work
            work += 1
            parent[child] = (state, chr(97+j))
            if separates(child):
                result = []
                while parent[child] is not None:
                    child, letter = parent[child]
                    result.append(letter)
                return ''.join(reversed(result)), work
            queue.append(child)
    return '=', work
