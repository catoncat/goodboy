"""Send only anonymous symbols to notice. Recount each menu independently."""
from collections import Counter, namedtuple
import subprocess

METHODS = ('lift', 'uniform', 'random_life', 'anomaly', 'likely')
FIELDS = ('condition seed day method actor cue target older previous prior_ppm '
          'updated_ppm prior_hits prior_n hits n pair_n actors questions').split()
Question = namedtuple('Question', 'row cue target prior updated prior_hits prior_n hits n pair_n')


def notice(packet):
    return subprocess.check_output(['./notice'], input=packet, text=True)


def examples():
    # Two training windows, a silent day and a context with no training support.
    packet = '4\n2\nAABC\nAADB\n3\n192\nBCD\n2\nAAB\nAAA\n19\nDBC\n1\nAAA\n37\nBCD\n1\nDDB\n'
    rows = notice(packet).splitlines()
    assert rows[:2] == ['menu 1 2', 'lift 0 1 2 500000 555555 1 2 1 1 1']
    assert rows[6:9] == ['menu 0 0', 'menu 1 1', 'lift 0 1 2 500000 500000 1 2 0 0 1']


def draws(state, sizes):
    mask = 2**32 - 1
    for n in sizes:
        while True:
            state ^= (state << 13) & mask
            state ^= state >> 17
            state ^= (state << 5) & mask
            if state <= mask - mask % n:
                yield (state - 1) % n
                break


def count(train):
    # Count on the original action tuples, independently of the wire alphabet.
    windows, pairs = Counter(), Counter()
    for s in train:
        windows.update(zip(s, s[1:], s[2:], s[3:]))
        pairs.update(zip(s, s[1:]))
    prior, updated, marginal = Counter(), Counter(), Counter()
    for (a, b, x, y), n in windows.items():
        prior[a, b] += n
        prior[a, b, y] += n
        updated[a, b, x] += n
        marginal[y] += n
    return windows, pairs, prior, updated, marginal


def reference(counts, case):
    windows, pairs, prior, updated, marginal = counts
    menu, per_actor = [], []

    def rise(q):
        return q.updated - q.prior

    for i, s in enumerate(case['rows']):
        a, b, x = s[-3:]
        if x == '-':
            continue
        start = len(menu)
        for y in case['order']:
            if y in (a, b, x):
                continue
            h, n = prior[a, b, y], prior[a, b]
            if not n:
                h, n = marginal[y], sum(marginal.values())
            r, m = windows[a, b, x, y], updated[a, b, x]
            p = 1_000_000 * h // n
            q = (1_000_000 * r + 8 * p) // (m + 8)
            menu.append(Question(i, x, y, p, q, h, n, r, m, pairs[b, x]))
        if len(menu) > start:
            per_actor.append(max(menu[start:], key=rise))
    # Every scheduled case has a menu. A missing question must fail the replay.
    assert menu, case['args']
    j, k = draws(case['salt'], [len(menu), len(per_actor)])
    return len(per_actor), len(menu), (
        max(menu, key=rise), menu[j], per_actor[k],
        min(per_actor, key=lambda q: q.pair_n), max(menu, key=lambda q: q.updated))


def ask(train, alphabet, cases):
    code = {word: chr(65 + i) for i, word in enumerate(alphabet)}

    def encode(row):
        return ''.join(code[word] for word in row)

    lines = [str(len(code)), str(len(train)), *map(encode, train), str(len(cases))]
    for c in cases:
        lines.extend([str(c['salt']), encode(c['order']), str(len(c['rows']))])
        lines.extend(map(encode, c['rows']))
    data = '\n'.join(lines) + '\n'
    output = notice(data)
    replies = iter(output.splitlines())
    counts = count(train)
    choices = []
    for c in cases:
        nr, nq, expected = reference(counts, c)
        assert next(replies) == f'menu {nr} {nq}'
        for method, want in zip(METHODS, expected):
            label, *tail = next(replies).split()
            i, x, y, *stats = map(int, tail)
            cue, target = alphabet[x], alphabet[y]
            assert label == method and Question(i, cue, target, *stats) == want, (c['args'], label)
            older, previous = c['rows'][i][-3:-1]
            values = [c['condition'], c['args'][0], c['args'][-1], label, c['actors'][i],
                      cue, target, older, previous, *stats, nr, nq]
            choices.append(dict(zip(FIELDS, values)))
    assert next(replies, None) is None
    return choices, data, output
