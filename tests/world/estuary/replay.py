"""Audit the Estuary event stream from opening stocks, with no policy code."""
from collections import Counter, namedtuple
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__:
    from .doors import Doors
    from .orders import Orders
else:
    from doors import Doors
    from orders import Orders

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


def audit(text, edits=None):
    """Supply the interventions to check reply stamps and automatic retry limits."""
    if edits is not None:
        edits = tuple(edits)
    events = {}
    frames = {}
    actors = []
    stock, positions, debt = [], [], {}
    meals = [0]*40
    waiting = {}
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
                orders.frame(tick, other, stock)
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
            assert meals[p[0]] == p[14], (tick, p)
            if tick == 0:
                stock.append(p[5:12])
                positions.append(p[1])
                learned[p[0]] = p[4]
                if len(stock) == 40:
                    stock.append([treasury] + [0]*6)
                    assert sum(s[0] for s in stock) == total and treasury == 18
                    doors = Doors(actors, other[4], closed, missed)
                    orders = Orders(doors, other, text, edits)
                assert other[:4] == [free, sum(ballots.values()), len(ballots), issue]
                assert other[5:14] == closed
            else:
                doors.person(tick, p)
                assert positions[p[0]] == p[1], (tick, p)
                assert stock[p[0]] == p[5:12], (tick, stock[p[0]], p)
        elif row[0] == 'M':
            continue  # Orders checks these against the matching resident's turn.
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
            orders.check_turn(e, positions, stock)
            handled = doors.receipt(e, events, positions, stock, move)
            if orders.receipt(e, events, positions, stock, move, change) or handled:
                continue
            if a in ('Buy', 'Bid', 'Borrow', 'Bargain', 'Refuse', 'Talk', 'News',
                     'Shift', 'Gift', 'Study', 'Busy', 'Decline', 'Tender', 'Setoff',
                     'TurnDown', 'BakeShift', 'BakeRefuse', 'AskLoan', 'LoanRefuse', 'Loan'):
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
            elif a == 'AskLoan':
                assert (i, j) not in debt and k == 0 and 1 <= n <= 3
            elif a in ('LoanRefuse', 'Loan'):
                req = events[r-1]
                assert (req.tick, req.act, req.qty) == (t, 'AskLoan', n)
                if a == 'LoanRefuse':
                    assert (req.who, req.peer, ref) == (j, i, r-1)
                else:
                    assert (req.who, req.peer) == (i, j) and extra == n
                    if ref:
                        assert {events[ref].who, events[ref].peer} == {i, j} and missed.get(j) != ref
                    assert stock[j][0] > n
                    move(j, i, 0, n)
                    debt[i, j] = (n, r)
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
            elif a == 'OfferSeat':
                proof = events[ref]
                assert proof.tick < t and proof.act in ('Talk', 'News', 'Supper')
                assert {proof.who, proof.peer} == {i, j} and missed.get(i) != ref
                assert i != j and positions[j] == at and stock[i][2] >= 2
            elif a in ('SeeYou', 'NoThanks'):
                proposal = events[ref]
                assert (proposal.act, proposal.who, proposal.peer, ref+1) == ('OfferSeat', j, i, r)
                if a == 'SeeYou':
                    assert extra and {events[extra].who, events[extra].peer} == {i, j}
                    assert missed.get(i) != extra
            elif a in ('Supper', 'Sit'):
                plan = events[ref]
                host, guest = plan.peer, plan.who
                assert plan.act == 'SeeYou' and {i,j} == {host,guest} and plan.at == at
                assert t == (plan.tick-1)//8*8+15 and missed.get(i) != ref
                if a == 'Sit':
                    assert not n and extra == (guest == i) and ref not in waiting
                    waiting[ref] = i
                else:
                    assert waiting.pop(ref) == j and positions[j] == at and extra == host
                    assert n == min(2, stock[host][2])
                    change(host, 2, -n)
                    meals[guest] += n > 0
                    meals[host] += n == 2
            elif a in ('Tea', 'Eat'):
                meals[i] += a == 'Eat'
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
                assert (a == 'FundFerry') == (passed and stock[40][0] - orders.held >= 2)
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
            elif a == 'Reconsider':
                assert i == 40 and j < 40 and at == positions[j] and extra & ~59 == 0
                assert n <= 736 and not (k or cost or ref)
            elif a == 'Mask':
                missed[i] = ref
            elif a == 'News':
                basis = events[ref]
                assert (basis.act == 'Repay' or (basis.act == 'Setoff' and basis.detail == 0))
                assert (basis.who, basis.peer) == (extra, i) and missed.get(i) != ref
            else:
                assert a in ('Rest', 'Ask', 'Refuse', 'Bid', 'Change', 'Busy', 'Invite',
                             'Talk', 'Hire', 'Decline', 'Refused', 'Wait'), e
    assert len(actors) == 40 and max(frames) == last
    return events, frames, debt


def score(exe, seed, mode=0, edits=(), ticks=224):
    events, frames, debts = audit(run(exe, seed, ticks, mode, edits))
    final = frames[ticks]
    return [sum(p[14] for p in final), min(p[14] for p in final),
            sum(p[18] for p in final), max(p[18] for p in final),
            sum(p[5] == 0 for p in final), sum(b[0] for b in debts.values())], Counter(
                e.act for e in events.values())


def ovens(exe):
    branches = []
    for mode, duration, meals, hunger in [(16, 0, 1089, 4050), (16, 1, 1559, 1229),
                                          (16, 206, 1080, 3917), (0, 0, 1725, 71)]:
        edits = [(19, 4, 7, 16000 + duration)] if duration else []
        ev, f, _ = audit(run(exe, 352478955, mode=mode | 64, edits=edits))
        assert [sum(p[k] for p in f[224]) for k in (14, 18)] == [meals, hunger]
        assert (ev[731].act, ev[731].who, ev[731].item) == ('Gather', 7, 4)
        assert ev[f[19][7][21]].act == ('Cook' if mode and not duration else 'Walk')
        assert all(f[t] == h[t] for h in branches for t in range(19))
        branches.append(f)
    base, once, repeat, _ = branches
    # Duration is not itself a meal, purchase or step. The first changed
    # physical choice comes much later than the first dated instruction.
    assert next(t for t in once if once[t] != repeat[t]) == 35
    assert [h[224][8][14] for h in (base, once)] == [40, 37]
    assert [h[224][8][18] for h in (base, once)] == [5, 36]
    assert sum(a[14] > b[14] for a, b in zip(once[224], base[224])) == 39
    assert all(a[14] > b[14] for a, b in zip(once[224], repeat[224]))
    print('One change, one habit and a town-wide rule had different effects.')


def appointments(exe):
    # Isolate rooms, letters and supper from later additions to the town.
    channels = 0xfffffc00

    def lived(off=0, edits=()):
        events, frames, _ = audit(run(exe, 37, 224, channels | off, edits))
        total = [sum(p[k] for p in frames[224]) for k in (14, 18)]
        counts = Counter(x.act for x in events.values())
        return events, frames, [*total, counts['Supper'], counts['Read'], counts['MoveIn']]

    e, f, summary = lived()
    assert summary == [1731, 46, 17, 45, 27]
    assert [(e[k].act, e[k].ref) for k in (1398, 1403, 1451, 1452, 1453)] == [
        ('Ask', 0), ('Read', 1398), ('OfferAid', 1403), ('Consent', 1451), ('Gift', 1452)]
    assert e[635].act == 'MoveIn' and e[1358].act == 'MoveOut' and e[1358].ref == 635
    assert [(e[k].act, e[k].ref) for k in (2986, 3031, 3032, 3592, 3599)] == [
        ('Talk', 0), ('OfferSeat', 2986), ('SeeYou', 3031), ('Sit', 3032), ('Supper', 3032)]
    assert (e[3599].qty, e[3599].detail) == (1, 22)
    assert [f[224][k][14] for k in (15, 22)] == [46, 44]
    m, g, after = lived(edits=[(79, 1, 22, 3032)])
    assert after[:2] == [1731, 56] and g[224][15][14] == 45
    assert all(f[t] == g[t] for t in range(79))
    assert (m[g[79][15][21]].act, m[g[79][22][21]].act) == ('Sit', 'Eat')
    assert lived(edits=[(79, 1, 3, 3032)])[2] == summary
    for off, expected in [(128, [1736, 85, 18, 0, 30]), (256, [1732, 48, 20, 22, 0]),
                          (512, [1730, 83, 0, 56, 32]), (64, [1730, 74, 0, 0, 0])]:
        assert lived(off)[2] == expected
    print('A single appointment affected its guest. Masking it for a bystander did not.')


def requests(exe):
    for observer, mask, direct in [(0, 0, False), (0, 1, False), (2, 1, False), (0, 1, True)]:
        edits = [(1, 3, 37, 0), (1, 1, observer, mask), (1, 6, 0, 0)]
        if direct:
            edits.append((1, 5, 0, 7370000))
        lines = run(exe, 1, 1, 0, edits).splitlines()
        visible = int(observer != 0 or not mask)
        assert [line for line in lines if line.startswith('M 7370000 ')] == [
            f'M 7370000 Gift 37 2 1 0 {visible} {2-visible}']
        ev, _, _ = audit('\n'.join(line for line in lines if not line.startswith('M ')))
        assert ev[3].who == 0 and ev[3].act == ('Gift' if visible or direct else 'Gather')
        assert ev[3].ref == visible


def test(exe):
    requests(exe)
    appointments(exe)
    ovens(exe)
    text = run(exe, mode=64)
    ev, frames, debts = audit(text)
    assert text == run(exe, mode=64)
    assert ev[2107].act == 'Repay'
    sale = next(e for e in ev.values() if e.tick == 50 and e.who == 3 and e.act == 'Borrow')
    assert sale.ref == 2107 and sale.peer == 2
    other, residents, _ = audit(run(exe, mode=64, edits=[(50, 1, 2, sale.ref)]))
    assert all(residents[t] == frames[t] for t in range(50))
    assert any(e.act == 'Refuse' and (e.tick, e.who, e.peer) == (50, 2, 3) for e in other.values())
    assert [frames[224][3][k] for k in (14, 18)] == [41, 5]
    assert [residents[224][3][k] for k in (14, 18)] == [42, 8]
    print('Without one receipt the buyer ate one more meal but spent three more ticks hungry.')
    for mode, meals, bad in [(48, 1013, 4404), (32, 1722, 80)]:
        _, lives, _ = audit(run(exe, seed=4, mode=mode | 64))
        assert [sum(p[k] for p in lives[224]) for k in (14,18)] == [meals,bad]
    for seed in [1, 2, 3, 4, 17, 173]:
        audit(run(exe, seed=seed, mode=64, edits=[(17, 0, 3, 13), (53, 3, seed % 40, 0)]))
    print('All 40 inventories, travel and the treasury matched on every tick.')


def purchases(exe):
    # Make one ordinary decision explicit, then substitute a walk in the same slot.
    seed = 2753099533

    def branch(move=0, mode=0):
        edits = [(2, 5, 21, move)] if move else []
        text = run(exe, seed, mode=mode, edits=edits)
        ev, frames, _ = audit(text, edits)
        return text, ev, [(frames[224][i][14], frames[224][i][18]) for i in (2, 14, 21)]

    text, ev, before = branch()
    assert branch(30090001)[0] == text
    _, changed, after = branch(1000001)
    assert all(ev[n] == changed[n] for n in range(1, 62))
    assert (ev[62].who, ev[62].peer, changed[62].act) == (21, 9, 'Walk')
    chain = [ev[n] for n in (62, 130, 252, 264)]
    assert [e.act for e in chain] == ['Order', 'Agree', 'Drop', 'Collect']
    assert [e.ref for e in chain] == [0, 62, 130, 252]
    assert before == [(41, 2), (45, 0), (43, 0)] and after == [(45, 0), (43, 2), (42, 0)]
    assert branch(mode=2048)[2] == [(44, 0), (43, 0), (41, 22)]
    print('Replaying the same bid preserved the journal. Walking redistributed meals.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        import turns
        exe = build(sys.argv[1] if len(sys.argv) > 1 else ROOT/'build/goodboy', tmp)
        test(exe)
        turns.test(exe)
        purchases(exe)
        for script in ('test_orders.py', 'test_offers.py'):
            subprocess.run([sys.executable, '-B', Path(__file__).with_name(script), exe], check=True)
