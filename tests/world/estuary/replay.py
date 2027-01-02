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
    subprocess.run([gb, 'release', exe, SRC / 'run.boy'], check=True)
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
    hired = set()
    offers = {}
    free = 0
    ballots = {}
    visitors = set()
    closed = [0]*9
    learned = [0]*40
    state = 0
    issue = 0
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
                assert other[:4] == [free, sum(ballots.values()), len(ballots), issue]
                assert other[5:14] == closed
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
                learned[p[0]] = p[4]
                if len(stock) == 40:
                    stock.append([treasury] + [0]*6)
                    assert sum(s[0] for s in stock) == total
                assert other[:4] == [free, sum(ballots.values()), len(ballots), issue]
                assert other[5:14] == closed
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
            if last != t:
                state = (t-1) % 32
                if state == 0:
                    ballots.clear()
                    visitors.clear()
                    assert not issue
                if state < 16:
                    visitors.update(a for a, l in enumerate(positions) if l in (6, 8))
            last = t
            if i != 40:
                assert positions[i] == at, e
            if a in ('Buy', 'Bid', 'Borrow', 'Bargain', 'Refuse', 'Talk', 'News',
                     'Shift', 'Gift', 'Study', 'Busy', 'Decline', 'Tender', 'Setoff',
                     'TurnDown', 'BakeShift', 'BakeRefuse'):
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
            elif a == 'Tender':
                assert debt[i, j] == (extra, ref) and 0 < cost <= extra
                assert 1 <= k <= 6 and cost == n*(1+(k == 6)) and 0 < n <= stock[i][k]
            elif a in ('TurnDown', 'Setoff'):
                bid = events[ref]
                assert r == ref+1 and bid.act == 'Tender' and bid.tick == t
                assert (bid.item, bid.qty) == (k, n)
                if a == 'TurnDown':
                    assert (bid.who, bid.peer) == (j, i) and cost == 0
                else:
                    assert (bid.who, bid.peer, bid.price) == (i, j, cost)
                    current, origin = debt.pop((i, j))
                    assert extra == current-cost and extra >= 0
                    move(i, j, k, n)
                    if extra:
                        debt[i, j] = (extra, origin)
            elif a == 'Repay':
                assert debt.pop((i, j)) == (cost, ref)
                move(i, j, 0, cost)
            elif a == 'Late':
                assert debt[i, j] == (n, ref) and events[ref].tick + 13 < t
            elif a in ('Walk', 'Ferry'):
                if a == 'Ferry':
                    assert {at, n} == {6, 8} and cost == int(not free)
                    assert max(closed[6], closed[8]) <= t
                    move(i, 40, 0, cost)
                else:
                    assert abs(at%3-n%3) + abs(at//3-n//3) == 1
                positions[i] = n
                if n != 3:
                    offers.pop(i, None)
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
                assert learned[j] and not learned[i] and cost == 1
                learned[i] = 1
                move(i, j, 0, cost)
            elif a == 'Change':
                closed[at] = t+n
            elif a == 'BakeOrder':
                assert at == 3 and i == j and k == 2 and cost == 2 and closed[3] <= t
                offers[i] = r
            elif a in ('BakeShift', 'BakeRefuse'):
                baker = j if a == 'BakeShift' else i
                assert ref == offers.pop(baker) and ref not in hired
                hired.add(ref)
                assert events[ref].act == 'BakeOrder' and events[ref].tick <= t < events[ref].tick+4
                if a == 'BakeShift':
                    assert at == 3 and k == 2 and cost == 2 and extra in (1, 4)
                    assert n == 3+learned[i] and stock[j][2] < 4 and closed[3] <= t
                    move(j, i, 0, cost)
                    change(j, extra, -1)
                    change(j, 2, n)
                else:
                    assert not n and not cost
            elif a == 'OfferFerryWood':
                assert not issue and 16 <= state < 20 and (j, k, n) == (40, 3, 2)
                issue = r
                move(i, j, k, n)
            elif a == 'VoteFerry':
                assert 20 <= state < 24 and issue and ref == issue and i not in ballots
                assert events[ref].who != i and extra == int(i in visitors)
                ballots[i] = extra
            elif a in ('FundFerry', 'FerryUnfunded', 'RejectFerry'):
                assert i == 40 and issue and ref == issue and state == 24
                assert j == events[issue].who
                passed = len(ballots) >= 10 and sum(ballots.values())*2 > len(ballots)
                assert (a != 'RejectFerry') == passed
                assert (a == 'FundFerry') == (passed and stock[40][0] >= 2)
                issue = 0
                if a == 'FundFerry':
                    assert (k, cost, extra) == (0, 2, 8)
                    free = r
                    move(i, j, 0, 2)
                else:
                    move(i, j, 3, 2)
            elif a == 'ResumeFares':
                assert ref == free and free and t == events[ref].tick+8
                free = 0
            elif a == 'Gift':
                move(i, j, k, n)
            elif a == 'Mask':
                missed[i] = ref
            elif a == 'News':
                basis = events[ref]
                assert (basis.act == 'Repay' or (basis.act == 'Setoff' and basis.detail == 0))
                assert (basis.who, basis.peer) == (extra, i) and missed.get(i) != ref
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
    assert ev[2107].act == 'Repay'
    sale = next(e for e in ev.values() if e.tick == 50 and e.who == 3 and e.act == 'Borrow')
    assert sale.ref == 2107 and sale.peer == 2
    other, residents, _ = audit(run(exe, edits=[(50, 1, 2, sale.ref)]))
    assert all(residents[t] == frames[t] for t in range(50))
    assert any(e.act == 'Refuse' and (e.tick, e.who, e.peer) == (50, 2, 3) for e in other.values())
    assert [frames[224][3][k] for k in (14, 18)] == [41, 5]
    assert [residents[224][3][k] for k in (14, 18)] == [42, 8]
    print('Without one receipt the buyer ate one more meal but spent three more ticks hungry.')
    for mode, meals, bad in [(48, 1013, 4404), (32, 1722, 80)]:
        _, lives, _ = audit(run(exe, seed=4, mode=mode))
        assert [sum(p[k] for p in lives[224]) for k in (14,18)] == [meals,bad]
    for seed in [1, 2, 3, 4, 17, 173]:
        audit(run(exe, seed=seed, edits=[(17, 0, 3, 13), (53, 3, seed % 40, 0)]))
    print('All 40 inventories, travel and the treasury matched on every tick.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        test(build(sys.argv[1] if len(sys.argv) > 1 else ROOT/'build/goodboy', tmp))
