"""After scoring, isolate the learned feature, coding order and horizon."""
from pathlib import Path
import csv
import sys
from collections import Counter
from statistics import mean

from transfer import BUDGETS, boards, convert, encode, invoke, metrics, official
from cavecheck import check, _first


def experiment(binary, out):
    expected = official()
    data = {k: (g, c) for k,g,c,n in boards() if 2 <= n <= 64}
    tables = {k: convert(*v) for k,v in data.items()}
    recorded = {}
    with (out / 'predictions.csv').open() as f:
        for row in csv.DictReader(f):
            if row['rename']=='0':
                recorded[int(row['budget']),int(row['learned']),row['case']] = (
                    row['word'],int(row['reads']),int(row['trials']),int(row['rounds']))
    # Every goal here has one distinct required value. Only the first regime is used.
    for t in tables.values():
        n = len(t[-1])
        assert len(set(t[-1]) - {n}) == 1
        for i in range(n):
            moves = [row[i] for row in t[:-1]]
            assert len(set(moves)) == len(moves)-moves.count(i)+int(i in moves)
    codes = [k for k in range(81) if k < 9 or
             (k%9 and (k//9+1)//2 != (k%9+1)//2)]
    assert len(codes) == 57
    def run(code, budget, rng=None):
        text = '\n'.join(encode(v, rng) for v in tables.values())+'\n'
        rows,_ = invoke(binary,code,budget,text.encode())
        assert len(rows) == len(data)
        results = {}
        for key,row in zip(data, rows):
            word, cost, count, rounds = row.split()
            assert 0 <= int(cost) <= budget
            check(*data[key],*expected[key],word)
            results[key] = word, int(cost), int(count), int(rounds)
        return results

    class Reverse:
        def sample(self, population, size):
            return list(reversed(population))
    with (out / 'controls.csv').open('w') as f:
        wr = csv.writer(f,lineterminator='\n')
        wr.writerow('budget ordering code total correct gains losses negative empty reads common_base common_reads fewer more'.split())
        for b in BUDGETS:
            all_results = {k:run(k,b) for k in codes}
            base = all_results[0]
            for k, res in all_results.items():
                wr.writerow([b,'default',k,*metrics(res,base)])
            assert all_results[7] == all_results[66] == all_results[68]
            for lesson, code in [(0,0), (10,66), (50,68), (100,68)]:
                assert all_results[code] == {k:recorded[b,lesson,k] for k in tables}
            dist = Counter(metrics(res,base)[1] for res in all_results.values())
            print('budget',b,'uniform orders',sorted(dist.items()),'mean',mean(dist.elements()))
            revbase = run(0,b,Reverse())
            for code,res in ((0,revbase),(68,run(68,b,Reverse()))):
                wr.writerow([b,'reverse',code,*metrics(res,revbase)])
                print('reverse',code,metrics(res,revbase))
            print('same outputs, cost, trials, searches for 7, 66, 68')
    # Only for diagnostics. Do not expose optimal solutions to the learner.
    with (out / 'unresolved.csv').open('w') as f:
        wr = csv.writer(f,lineterminator='\n')
        wr.writerow(['case','lucky','length_if_lucky','reads'])
        for k,(g,c) in data.items():
            word,cost,_,_ = recorded[BUDGETS[1],100,k]
            if word == '?':
                lucky = expected[k][1]
                length = len(_first(tuple(g), c, 256)) if lucky else ''
                wr.writerow([k, int(lucky), length, cost])
    with (out / 'summary.csv').open() as f:
        copies = [r for r in csv.DictReader(f) if r['rename'] != '0']
    for learned in ['0','100']:
        subset = [r for r in copies if r['learned']==learned]
        print('renumber',learned, {field:sum(int(r[field]) for r in subset)
                                    for field in ('correct','gains','losses','reads')})
        if learned == '100':
            delta = [int(r['gains'])-int(r['losses']) for r in subset]
            print('net gains',delta)

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
