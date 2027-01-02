"""Check a fixed panel with common inputs and disjoint runs for every arm."""
import argparse
import csv
import io
import sys
import tempfile
from collections import Counter
from pathlib import Path

from weather import cases
from replay import SRC, ROOT, audit, build, run

REPORT = Path(__file__).with_name('transfer.tsv')
ARMS = (0, 30, 1, 2, 4, 8, 16, 32, 48)
HEADER = ('group case seed flags meals hungry worst affected unpaid cashless shifts '
          'workers late agreed denied passed rejected talks less more worse better').split()

def measure(exe, seed, edits, mode):
    events, frames, debt = audit(run(exe, seed, 224, mode | 64, edits))
    people = frames[224]
    counts = Counter(e.act for e in events.values())
    earners = [e.who for e in events.values() if e.act in ('Shift', 'BakeShift')]
    return people, [sum(p[14] for p in people), sum(p[18] for p in people),
                    max(p[18] for p in people), sum(p[18] > 0 for p in people),
                    sum(n for n, _ in debt.values()), sum(not p[5] for p in people),
                    len(earners), len(set(earners)), counts['Late'], counts['Setoff'],
                    counts['TurnDown'], counts['FundFerry'], counts['RejectFerry'],
                    counts['Talk'] + counts['News']]

def panel(exe, group, cases):
    for tag, seed, edits in cases:
        baseline = {}
        for mode in ARMS:
            people, data = measure(exe, seed, edits, mode)
            baseline[mode] = (people, data)
        for mode, (people, data) in baseline.items():
            # Last four fields always describe the candidate relative to this row.
            target = baseline[0 if mode != 48 else 32][0]
            changes = [sum((a[k]-b[k])*direction > 0 for a, b in zip(target, people))
                       for k in (14, 18) for direction in ((-1, 1) if k == 14 else (1, -1))]
            yield [group, tag, seed, mode, *data, *changes]

def check(exe, show=False):
    rows = list(panel(exe, 'dev', [('d'+str(x), x, []) for x in (37,1,3,4,17,173)]))
    rows.extend(panel(exe, 'transfer', cases()))
    out = io.StringIO()
    w = csv.writer(out, delimiter='\t', lineterminator='\n')
    w.writerow(HEADER)
    w.writerows(rows)
    if show:
        print(out.getvalue(), end='')
    else:
        if out.getvalue() != REPORT.read_text():
            sys.exit('Panel changed. Use --print to inspect the differences.')
        print('Rebuilt', len(rows), 'audited town histories.')
    print('flags', *HEADER[4:], file=sys.stderr)
    for mode in ARMS:
        group = [row for row in rows if row[0]=='transfer' and row[3]==mode]
        print(mode, *(max(r) if k=='worst' else sum(r)
                      for k,r in zip(HEADER[4:],zip(*(row[4:] for row in group)))),file=sys.stderr)

if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions must be enabled')
    run_args = argparse.ArgumentParser(description=__doc__)
    run_args.add_argument('--print', action='store_true', dest='show')
    opts = run_args.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(build(ROOT/'build/goodboy', tmp), opts.show)
