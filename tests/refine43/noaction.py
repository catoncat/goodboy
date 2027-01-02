"""From repository root, run nice -n 16 python3 -B noaction.py [--save NEW.mem].

Uses only v93 course.txt, growth.tsv, course.mem, compiler sources and the
Goodboy toolchain. No problem model, transformed costs or exam input is used.
"""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import subprocess
import tempfile

COURSE = Path('evidence/practice43/final')
METHODS = (*range(20), *range(21, 26))
EXHAUSTED = 10000001
# Reuse ap_choose verbatim. The sweep changes selector inputs only.
ENTRY = """
fn main() {
    let card=arg(0u);
    while true {
        let line=read_line();
        if eof() { break; }
        let s=scanner(line);
        let x=new u32[5u];
        each i in 5u {
            if s.next_token()!=256u { panic("missing feature"); }
            x[i]=s.token_value();
        }
        let count=x[1u];
        let pick=ap_choose(x,card);
        var flips=0u;
        var appended=0u;
        each n in 64u {
            x[1u]=n+1u;
            if ap_choose(x,card)!=pick {
                flips=flips+1u;
                if n+1u>count { appended=appended+1u; }
            }
        }
        print(show(pick)+" "+show(flips)+" "+show(appended));
    }
}
"""


def run(*cmd, data=''):
    return subprocess.run(cmd, input=data, text=True, check=True,
                          stdout=subprocess.PIPE, timeout=60).stdout


def compile_tools(tmp):
    code = Path('compiler/experience.boy').read_text()
    selector = tmp/'native.boy'
    selector.write_text(code[code.index('fn ap_pair('):code.index('fn ap_select(')] + ENTRY)
    for name, src in [('learn', 'compiler/remember.boy'), ('select', selector)]:
        run('build/goodboy', 'release', tmp/name, src)


def read_course():
    rows = []
    for line in (COURSE/'course.txt').read_text().splitlines():
        values = tuple(map(int, line.split()))
        tag, features, costs = values[0], values[1:6], values[6:]
        assert tag == 93 and len(costs) == len(METHODS)
        assert 1 <= features[1] <= 64 and 0 <= min(costs) <= max(costs) < EXHAUSTED
        rows.append((features, costs))
    boundaries = {}
    begin = 0
    with (COURSE/'growth.tsv').open() as f:
        for r in csv.DictReader(f, delimiter='\t'):
            end = int(r['count'])
            assert begin < end and r['after'] not in boundaries
            boundaries[r['after']] = (begin, end)
            begin = end
    assert begin == len(rows) == 553 and len(boundaries) == 13
    return rows, boundaries


def train(tmp, rows, constant=None):
    lines = []
    for x, losses in rows:
        if constant is not None:
            x = (x[0], constant, *x[2:])
        lines.append(' '.join(map(str, (93, *x, *losses))) + '\n')
    card = run(tmp/'learn', data=''.join(lines)).strip()
    assert len(card) == 30 and card.startswith('93') and card.isdigit()
    if constant is not None:
        assert all(card[k:k+2] != '01' for k in (2, 6, 10))
    return card


def select(tmp, rows, card):
    lines = ''.join(' '.join(map(str, x)) + '\n' for x, _ in rows)
    decisions = run(tmp/'select', card, data=lines).splitlines()
    assert len(decisions) == len(rows)
    return [tuple(map(int, line.split())) for line in decisions]


def best(rows):
    totals = [sum(col) for col in zip(*(loss for _, loss in rows))]
    return totals.index(min(totals)), min(totals)


def evaluate(tmp, source, training, test):
    full = train(tmp, training)
    masked = train(tmp, training, 1)
    assert train(tmp, training, 64) == masked
    fixed, _ = best(training)
    raw, hidden = select(tmp, test, full), select(tmp, test, masked)
    totals = [0] * 15
    for ((x, fees), (a, flips, more), (b, f, m)) in zip(test, raw, hidden):
        assert (f, m) == (0, 0)
        u, v, w = fees[fixed], fees[METHODS.index(a)], fees[METHODS.index(b)]
        lo = min(fees)
        record = [1, u, v, w, u == lo, v == lo, w == lo, a != b, w < v, w == v, w > v,
                  flips > 0, flips, more > 0, more]
        totals = [k + delta for k, delta in zip(totals, record)]
    print(source, *totals, METHODS[fixed], full, masked)
    return full, masked, totals


def source_overlap(rows, boundaries):
    owners = defaultdict(set)
    conditional = defaultdict(set)
    constant = 0
    for name, (start, stop) in boundaries.items():
        block = rows[start:stop]
        constant += len({x[1] for x, _ in block}) == 1
        for x, _ in block:
            owners[x[1]].add(name)
            conditional[(name, x[0], *x[2:])].add(x[1])
    print('sources with one count', constant, 'rows with source identified by count',
          sum(len(owners[x[1]]) == 1 for x, _ in rows),
          'mixed cells within source', sum(len(v) > 1 for v in conditional.values()))


def empirical_floor(rows):
    groups = defaultdict(lambda: defaultdict(list))
    for x, loss in rows:
        groups[(x[0], *x[2:])][x[1]].append((x, loss))
    exact = reduced = mixed = conflicts = 0
    examples = []
    for key, by_count in groups.items():
        separate = sum(best(group)[1] for group in by_count.values())
        pooled = best([r for group in by_count.values() for r in group])[1]
        exact += separate
        reduced += pooled
        mixed += len(by_count) > 1
        if pooled > separate:
            conflicts += 1
            winners = [(n, len(group), METHODS[best(group)[0]]) for n, group in sorted(by_count.items())]
            examples.append((pooled - separate, key, winners))
    print('descriptive cell minima: full masked gap mixed_cells conflicts',
          exact, reduced, reduced-exact, mixed, conflicts)
    if examples:
        print('largest gap, other features, (actions, cases, one minimizing method)', max(examples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', type=Path, help='exclusive new no-action-count memory file')
    args = parser.parse_args()
    rows, boundaries = read_course()
    print('source n fixed full masked best_fixed best_full best_masked changed less same more',
          'affected_any flip_pairs affected_append append_pairs fixed_id full_mem masked_mem')
    with tempfile.TemporaryDirectory(prefix='gb-noaction-') as tmp:
        d = Path(tmp)
        compile_tools(d)
        original, masked, _ = evaluate(d, 'in_sample', rows, rows)
        assert original == (COURSE/'course.mem').read_text().strip()
        folds = [evaluate(d, name, rows[:a] + rows[b:], rows[a:b])[2]
                 for name, (a, b) in boundaries.items()]
    print('out_of_source', *map(sum, zip(*folds)))
    delta = [r[3] - r[2] for r in folds]
    print('masked vs full by source: cheaper tied dearer',
          sum(v < 0 for v in delta), delta.count(0), sum(v > 0 for v in delta))
    source_overlap(rows, boundaries)
    print('masked flips all zero; pairs tested per learner',
          len(rows)*63, 'of which append only', sum(64-x[1] for x, _ in rows))
    empirical_floor(rows)
    if args.save:
        with args.save.open('x') as f:
            print(masked, file=f)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without -O')
    main()
