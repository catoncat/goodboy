"""Extra negative controls. Run from the repository root after make kit.

    nice -n 16 python3 -B tests/practice43/permutation.py

Reuse the frozen v93 curriculum and trial ledger. A permutation keeps each
25-way loss vector intact. It cannot change the best single training method.
The held-out ledger is opened only after every native selection has been made.
"""
import csv
from pathlib import Path
import random
import statistics
import tempfile
from ablate import choose, load_costs
from train import G, run

DATA = Path('evidence/practice43/final')
ARCHIVED = 412713
SEEDS = range(ARCHIVED + 1, ARCHIVED + 65)


def learn():
    rows = [line.split() for line in (DATA/'course.txt').read_text().splitlines()]
    assert len(rows) == 553 and all(len(r) == 31 and r[0] == '93' for r in rows)
    features = [' '.join(r[:6]) for r in rows]
    losses = [' '.join(r[6:]) for r in rows]
    with tempfile.TemporaryDirectory(prefix='gb-permute-') as tmp:
        exe = Path(tmp)/'learn'
        run(G, 'release', exe, G.with_name('remember.boy'))
        cards = []
        for seed in (None, ARCHIVED, *SEEDS):
            order = losses.copy()
            if seed is not None:
                random.Random(seed).shuffle(order)
            lessons = ''.join(x + ' ' + y + '\n' for x, y in zip(features, order))
            card = run(exe, stdin=lessons).strip()
            assert len(card) == 30 and card.startswith('93') and card.isascii() and card.isdigit()
            cards.append(card)
    assert cards[:2] == [(DATA/f).read_text().strip() for f in ('course.mem', 'shuffled.mem')]
    return cards


def score(picks):
    costs = load_costs(DATA)
    assert costs.keys() == picks.keys() and len(picks) == 106
    assert all(set(c) == set(range(26)) for c in costs.values())
    with (DATA/'trials.tsv').open() as src:
        for row in csv.DictReader(src, delimiter='\t'):
            key = row['family'], int(row['index'])
            assert picks[key][:2] == [int(row['after553']), int(row['shuffled'])]
    return [sum(costs[key][v[i]][0] for key, v in picks.items()) for i in range(66)]


def main():
    cards = learn()
    picks = choose(cards)
    real, archived, *totals = score(picks)
    print('553 lessons, 106 frozen inputs, 26 complete trials each')
    print('memory and all per-input selections reproduced for both saved cards')
    print('original', cards[0], real)
    print('archived', ARCHIVED, cards[1], archived)
    print('seed memory work_estimate')
    for seed, card, total in zip(SEEDS, cards[2:], totals):
        print(seed, card, total)
    patterns = set(zip(*(v[2:] for v in picks.values())))
    print('64 additional shuffles, distinct cards', len(set(cards[2:])),
          'distinct selection vectors', len(patterns), 'distinct totals', len(set(totals)))
    print('min q1 median q3 max', min(totals),
          *statistics.quantiles(totals, n=4, method='inclusive'), max(totals))
    print('mean', statistics.mean(totals))
    print('work vs original: less', sum(t < real for t in totals), 'equal', totals.count(real),
          'more', sum(t > real for t in totals), 'less or equal', sum(t <= real for t in totals))
    print('Descriptive control only. Reuses four related sets of cases and recorded work,')
    print('with no new independent domains, timing measurement or parameter tuning.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without Python -O')
    main()
