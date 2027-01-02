"""Exact post-hoc distribution for two independently uniform priority IDs.
Usage: python3 -B nulls.py ROOT OUT       (ROOT already has a built kit).
"""
from collections import Counter
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
from subprocess import run, check_output
import sys
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("assertions required")
root, out = (Path(p).resolve() for p in sys.argv[1:])
out.mkdir(exist_ok=True, parents=True)
tests = root / 'tests/experience43'
frozen = root / 'evidence/experience43/questions'
for entry in (frozen / 'FROZEN.sha256').read_text().splitlines():
    digest, path = entry.split()
    assert sha256((root / path).read_bytes()).hexdigest() == digest, path
sys.dont_write_bytecode = True
sys.path.insert(0, str(tests))
from judge import reference, replay

def regime(row):
    n, m, *cells = map(int, row.split())
    counts = Counter(t for t in cells[m*n:] if t != n)
    return int(len(set(counts.values())) > 1)

rows = [r for g in ('c','d') for r in (tests / f'exam-{g}.txt').read_text().splitlines()]
answers = [reference(x) for x in rows]
assert len(rows) == 58 and '?' not in answers
assert answers == (tests / 'verified.txt').read_text().splitlines()
groups = list(map(regime, rows))
data = '\n'.join(rows) + '\n'
codes = [k for k in range(81) if k < 9 or
         (k % 9 and (k // 9 + 1) // 2 != (k % 9 + 1) // 2)]
assert len(codes) == 57
learned = int((frozen / 'memory.txt').read_text())
assert learned == 5576
selected = learned % 81, learned // 81

def trial(exe, a, b, limit):
    raw = check_output([exe, str(a + 81*b), str(limit)], input=data, text=True, timeout=10)
    records = [line.split() for line in raw.splitlines()]
    assert len(records) == len(rows)
    for row, ans, (word, reads, proposed, calls) in zip(rows, answers, records):
        assert 0 <= int(reads) <= limit and word in ('?', ans)
        if word not in ('?', '-'):
            assert replay(row, word)
    return records

def tally(records, g):
    part = [entry for entry, group in zip(records, groups) if group == g]
    return sum(e[0]!='?' for e in part), sum(int(e[1]) for e in part)

def compare(sample, v):
    return sum(x>v for x in sample), sum(x==v for x in sample), sum(x<v for x in sample)

def report(exe, limit, writer):
    same = {a: trial(exe,a,a,limit) for a in codes}
    # Group selection is the only use of the two independent policy IDs.
    # Cross-check the reconstruction on distinct IDs including swapped pairs.
    for a,b in ((0,68),(68,0),(73,7),(7,73),(16,37),(37,16),(8,78),(78,8)):
        assert a in codes and b in codes
        assert trial(exe,a,b,limit) == [same[(a,b)[g]][i] for i,g in enumerate(groups)]
    totals = {}
    for a in codes:
        left, right = tally(same[a],0), tally(same[a],1)
        writer.writerow([limit,a,*left,*right])
        totals[a] = left,right
    scores = {(a,b): tuple(x+y for x,y in zip(totals[a][0],totals[b][1]))
              for a,b in product(codes, repeat=2)}
    wins,reads = zip(*scores.values())
    hit,cost = scores[selected]
    print('budget',limit,'cold',scores[0,0],'trained',scores[selected])
    print('correct histogram',sorted(Counter(wins).items()),'mean',round(sum(wins)/len(wins),3))
    print('correct > = <',compare(wins,hit),'reads < = >',compare(reads,cost)[::-1])
    print('reads min median mean max',min(reads),median(reads),round(sum(reads)/len(reads),1),max(reads))
    print('same correct, reads < = >',compare([r for w,r in scores.values() if w==hit],cost)[::-1])
    print('strictly more correct AND fewer reads',sum(w>hit and r<cost for w,r in scores.values()))

print('group sizes',groups.count(0),groups.count(1),'pairs',len(codes)**2)
with TemporaryDirectory() as tmp, (out / 'nulls.csv').open('w',newline='') as f:
    exe = Path(tmp) / 'ask'
    run([root / 'build/goodboy','release',exe,
         *sorted((root / 'tools/experience43/questions').glob('*.boy'))],check=True,cwd=root)
    writer = csv.writer(f,lineterminator='\n')
    writer.writerow('limit priority correct0 reads0 correct1 reads1'.split())
    for limit in (50_000,2_000_000):
        report(exe,limit,writer)
