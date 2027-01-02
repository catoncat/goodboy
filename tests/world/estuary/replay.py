"""Audit the Estuary event stream from opening stocks, with no policy code."""
from collections import Counter, namedtuple
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'examples' / 'estuary'
Event = namedtuple('Event', 'serial tick act who peer at item qty price ref detail')


def build(gb, work):
    exe = Path(work) / 'estuary'
    subprocess.run([gb, 'release', exe, *sorted(SRC.glob('*.boy'))], check=True)
    return exe


def run(exe, seed=37, ticks=224, mode=0, edits=(), detail=2):
    args = [seed, ticks, mode, detail, *(v for row in edits for v in row)]
    return subprocess.check_output([exe, *map(str, args)], text=True)


def audit(text):
    events = {}
    frames = {}
    actors = []
    stock, positions, debt = [], [], {}
    missed = {}
    last = 0

    def move(i, j, k, n):
        assert 0 <= k < 7 and 0 <= n <= stock[i][k]
        stock[i][k] -= n
        stock[j][k] += n

    def change(i, k, diff):
        stock[i][k] += diff
        assert stock[i][k] >= 0

    for raw in text.splitlines():
        row = raw.split()
        if row[0] == 'T':
            tick, count, money, treasury, *other = map(int, row[1:])
            assert len(actors) == 40 or tick == 0
            assert count == len(events) and tick not in frames
            if tick:
                assert treasury == stock[40][0] and money == total and last == tick
                assert sum(s[0] for s in stock) == total
            else:
                total = money
            actors = []
            frames[tick] = actors
        elif row[0] == 'P':
            p = list(map(int, row[1:]))
            assert p[0] == len(actors) < 40 and p[1] < 9
            actors.append(p)
            if tick == 0:
                stock.append(p[5:12])
                positions.append(p[1])
                if len(stock) == 40:
                    stock.append([treasury] + [0]*6)
                    assert sum(s[0] for s in stock) == total
            else:
                assert positions[p[0]] == p[1], (tick, p)
                assert stock[p[0]] == p[5:12], (tick, stock[p[0]], p)
        else:
            assert row[0] == 'E'
            e = Event(*map(int, row[1:3]), row[3], *map(int, row[4:]))
            r, t, a, i, j, at, k, n, cost, ref, extra = e
            assert r == len(events)+1 and 0 <= ref < r and last <= t <= last+1 and 0 <= at < 9, e
            assert 0 <= i <= 40 and 0 <= j <= 40
            events[r] = e
            last = t
            if i != 40:
                assert positions[i] == at, e
            if a in ('Buy', 'Bid', 'Borrow', 'Bargain', 'Refuse', 'Talk', 'News',
                     'Shift', 'Gift', 'Study', 'Busy', 'Decline'):
                assert i != j and positions[j] == at, e
            if a in ('Buy', 'Borrow', 'Bargain'):
                if a != 'Buy':
                    bid = events[r-1]
                    assert (bid.act, bid.who, bid.peer, bid.tick) == ('Bid', i, j, t)
                    assert cost == bid.price
                if ref:
                    proof = events[ref]
                    assert {proof.who, proof.peer} == {i, j} and missed.get(j) != ref, (proof, e)
                move(i, j, 0, cost)
                move(j, i, k, n)
                if a == 'Borrow':
                    assert (i, j) not in debt and extra > 0 and extra+cost == bid.detail
                    debt[i, j] = (extra, r)
            elif a == 'Repay':
                assert debt.pop((i, j)) == (cost, ref)
                move(i, j, 0, cost)
            elif a == 'Late':
                assert debt[i, j] == (n, ref) and events[ref].tick + 13 < t
            elif a in ('Walk', 'Ferry'):
                if a == 'Ferry':
                    assert {at, n} == {6, 8}
                    move(i, 40, 0, cost)
                else:
                    assert abs(at%3-n%3) + abs(at//3-n//3) == 1
                positions[i] = n
            elif a in ('Tea', 'Eat'):
                change(i, k, -n)
            elif a == 'Gather':
                assert {0: 1, 6: 4, 2: 5, 5: 3}[at] == k
                change(i, k, n)
                change(i, 6, -extra)
            elif a == 'Cook':
                assert k in (1, 4) and (n == 1 or at == 3 and n in (3, 4))
                change(i, k, -1)
                change(i, 2, n)
            elif a == 'Carve':
                change(i, 3, -2)
                change(i, 6, 1)
            elif a == 'Shift':
                assert events[ref].act == 'Hire' and events[ref].who == j
                move(j, i, 0, cost)
                change(j, k, n)
            elif a == 'Study':
                move(i, j, 0, cost)
            elif a == 'Gift':
                move(i, j, k, n)
            elif a == 'Mask':
                missed[i] = ref
            elif a == 'News':
                assert events[ref].act == 'Repay' and events[ref].who == extra and events[ref].peer == i
            else:
                assert a in ('Rest', 'Ask', 'Refuse', 'Bid', 'Change', 'Busy', 'Invite',
                             'Talk', 'Hire', 'Decline'), e
    assert len(actors) == 40 and max(frames) == last
    return events, frames, debt


def score(exe, seed, mode=0, edits=(), ticks=224):
    events, frames, debts = audit(run(exe, seed, ticks, mode, edits))
    final = frames[ticks]
    return [sum(p[14] for p in final), min(p[14] for p in final),
            sum(p[18] for p in final), max(p[18] for p in final),
            sum(p[5] == 0 for p in final), sum(b[0] for b in debts.values())], Counter(
                e.act for e in events.values())


def test(exe):
    text = run(exe)
    ev, frames, debts = audit(text)
    assert text == run(exe)
    assert ev[2125].act == 'Repay' and ev[2403].ref == 2125 and ev[2403].act == 'Borrow'
    other, residents, _ = audit(run(exe, edits=[(54, 1, 37, 2125)]))
    assert all(residents[t] == frames[t] for t in range(54))
    assert other[2404].act == 'Refuse'
    assert frames[224][5][14] == 41 and residents[224][5][14] == 40
    assert frames[224][5][18] == 0 and residents[224][5][18] == 7
    print('Removing repayment receipt 2125 changed the next decision and one meal.')
    for seed in [1, 2, 3, 4, 17, 173]:
        audit(run(exe, seed=seed, edits=[(17, 0, 3, 13), (53, 3, seed % 40, 0)]))
    print('All 40 inventories, travel and the treasury matched on every tick.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        test(build(sys.argv[1] if len(sys.argv) > 1 else ROOT/'build/goodboy', tmp))
