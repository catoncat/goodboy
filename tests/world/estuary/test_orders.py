"""Run from tests/world/estuary with python3 -B test_orders.py TOWN."""
from pathlib import Path
import sys

if __package__:
    from .orders import menus
    from .replay import audit, run
else:
    from orders import menus
    from replay import audit, run


def command(t, i, op, peer=0, value=0):
    return t, 5, i, op * 1000000 + peer * 10000 + value


def wait(i, first, last):
    return [command(t, i, 10) for t in range(first, last + 1)]


def walk(t, i):
    return command(t, i, 1, 0, 4)


def through(edits, tick):
    return [e for e in edits if e[0] <= tick]


def show(t, i):
    return t, 6, i, 0


def reply(t, i, pair):
    code, stamp = pair
    assert stamp
    return [(t, 5, i, code), (t, 7, i, stamp)]


def reject(text, edits, label, target=None):
    try:
        audit(text, edits)
    except AssertionError as failure:
        # An altered receipt must fail there, before later inventory checks.
        if target is not None and failure.args != (target,):
            raise
        return
    raise AssertionError(f'accepted corruption: {label}')


class Trace:
    def __init__(self, exe, ticks, edits=(), mode=0):
        self.edits = sorted(edits, key=lambda row: row[0])
        self.text = run(exe, 37, ticks, 2048 | mode, self.edits)
        self.menu = menus(self.text)
        self.events, self.frames, self.debt = audit(self.text, self.edits)
        self.town = [s for s in self.text.splitlines() if s.startswith('T ')]
        assert len(self.frames) == len(self.town) == ticks + 1
        assert all(int(s.split()[9]) == (2048 | mode) for s in self.town)

    def choice(self, t, i, act):
        pair, = [key for key, row in self.menu[t, i].items() if row[0] == act]
        return pair

    def held(self, t):
        return tuple(map(int, self.town[t].split()[-2:]))

    def turn(self, t, i, act):
        e = self.events[self.frames[t][i][21]]
        assert (e.tick, e.who, e.act) == (t, i, act), e
        return e

    def corrupt(self, e, **fields):
        target = e._replace(**fields)
        old, new = ('E ' + ' '.join(map(str, row)) for row in (e, target))
        assert old != new and old in self.text
        changed = self.text.replace(old, new, 1)
        reject(changed, self.edits, (e, fields), target)
        # The physical rules must also catch an impossible receipt without
        # access to the player's command. Refused alone omits the stamp.
        if target.act != 'Refused':
            reject(changed, None, (e, fields), target)

    def legacy(self):
        return '\n'.join(' '.join(s.split()[:28]) if s.startswith('T ') else s
                         for s in self.text.splitlines())


def check(exe):
    auto = Trace(exe, 22, [show(22, 25), show(22, 31)])
    sold = auto.turn(22, 31, 'Collect')
    step = auto.turn(21, 25, 'Walk')
    assert auto.events[sold.ref].act == 'Drop' and step.detail == 11
    auto.corrupt(step, ref=auto.turn(17, 31, 'Order').serial)
    auto.corrupt(step, detail=8)
    auto.corrupt(auto.turn(17, 25, 'PassOrder'), qty=1)

    # List each reply on the branch where it will be used. The earlier
    # choices of other residents can change the ID of the current receipt.
    offer = command(1, 8, 30, 25, 1)
    direct = [command(1, 1, 10), command(1, 35, 30, 1, 2)]
    declined = [command(1, 9, 10), command(1, 21, 30, 9, 1)]
    opening = [offer] + direct + declined
    listed = Trace(exe, 2, opening + [show(1, 25), show(2, 1), show(2, 9)])
    counter = reply(1, 25, listed.choice(1, 25, 'Counter'))
    accept = reply(2, 1, listed.choice(2, 1, 'Agree'))
    raise_price = reply(2, 9, listed.choice(2, 9, 'Counter'))
    bids = opening + counter + accept + raise_price
    quotes = Trace(exe, 2, bids + [show(2, 8), show(2, 21)])
    agree = reply(2, 8, quotes.choice(2, 8, 'Agree'))
    decline = reply(2, 21, quotes.choice(2, 21, 'PassOrder'))

    # Deposit one, counter at two, top up, then deliver at site four.
    route = [walk(2, 25), walk(3, 25), walk(3, 8), walk(4, 8)]
    paths = route + [walk(3, 1), walk(2, 35)] + wait(35, 3, 6)
    deals = bids + agree + decline + paths
    ready = Trace(exe, 4, through(deals, 4) + [show(4, 25), show(4, 1)])
    drop = reply(4, 25, ready.choice(4, 25, 'Drop'))
    other_drop = reply(4, 1, ready.choice(4, 1, 'Drop'))
    delivered = deals + drop + other_drop + wait(8, 5, 7)
    pickups(exe, delivered)
    counter_expiry(exe, offer, counter)

    delivery = [offer] + counter + agree + route + drop
    parcel = Trace(exe, 5, delivery + [(5, 3, 8, 0), show(5, 8)])
    take = parcel.choice(5, 8, 'Collect')
    delivery_expiry(exe, delivery + direct + accept, take)
    deadlines(exe, offer, agree)
    collateral(exe, delivery, take)
    consent(exe, offer, listed, route, parcel)
    cooldown(exe)
    print('Seed 37 order traces passed, including consent, custody, refunds and corruption controls.')


def pickups(exe, delivered):
    pickup = Trace(exe, 8, delivered + [show(7, 35), show(7, 8), show(8, 8)])
    collect = reply(7, 35, pickup.choice(7, 35, 'Collect'))
    dispute = reply(8, 8, pickup.choice(8, 8, 'Dispute'))
    aged = Trace(exe, 8, delivered + collect + dispute)
    fresh = aged.turn(7, 35, 'Collect')
    stale = aged.turn(8, 8, 'Dispute')
    assert aged.events[fresh.ref].tick == aged.events[stale.ref].tick == 4
    assert list(pickup.menu[8, 8].values()) == [('Dispute', 25, 2, 1, 2, stale.ref, 4)]
    old_code, old_stamp = pickup.choice(7, 8, 'Collect')
    code, stamp = pickup.choice(8, 8, 'Dispute')
    assert code != old_code and stamp != old_stamp
    row = f'M {code} Dispute 25 2 1 2 {stale.ref} 4 {stamp}'
    assert row in pickup.text
    for bad in (row.replace('Dispute', 'Collect'), row.replace(str(code), str(old_code)),
                row.rsplit(' ', 1)[0], row.replace(str(stamp), str(old_stamp))):
        reject(pickup.text.replace(row, bad), pickup.edits, bad)
    assert aged.turn(2, 21, 'PassOrder').price == 1
    assert aged.frames[7][1][5] == pickup.frames[7][1][5] + 2
    assert aged.frames[7][35][7] == aged.frames[6][35][7] + 1
    assert [aged.held(t) for t in range(1, 9)] == [
        (4, 0), (4, 0), (4, 0), (4, 2), (4, 2), (4, 2), (2, 1), (0, 0)]
    stale_collect = reply(8, 8, (old_code, old_stamp))
    denied = Trace(exe, 8, delivered + collect + stale_collect)
    assert denied.turn(8, 8, 'Refused').detail == stale_collect[0][3]
    assert denied.held(8) == (2, 1) and denied.frames[8][8][5] + 2 == aged.frames[8][8][5]
    assert denied.frames[8][8][7] == aged.frames[8][8][7]
    assert denied.frames[8][25][5:12] == aged.frames[8][25][5:12]
    aged.corrupt(fresh, act='Dispute')
    aged.corrupt(stale, act='Collect')
    aged.corrupt(stale, ref=fresh.ref)
    aged.corrupt(aged.turn(2, 21, 'PassOrder'), price=2)
    aged.corrupt(aged.turn(1, 25, 'Counter'), price=1)
    aged.corrupt(aged.turn(2, 8, 'Agree'), ref=aged.turn(1, 8, 'Order').serial)
    aged.corrupt(aged.turn(1, 8, 'Order'), peer=26)  # Neighbor, wrong trade.
    aged.corrupt(aged.turn(1, 8, 'Order'), peer=1)  # Distant cook.
    aged.corrupt(aged.turn(1, 26, 'Buy'), act='Order', detail=4)  # Cook already bound.
    aged.corrupt(aged.turn(2, 8, 'Agree'), who=25, peer=8)  # Answering one's own counter.
    aged.corrupt(aged.turn(2, 25, 'Walk'), act='Drop', peer=8, item=2, qty=1, price=2,
                 ref=aged.turn(2, 8, 'Agree').serial, detail=4)  # Still at the docks.
    aged.corrupt(aged.turn(4, 25, 'Drop'), peer=35)
    for tail in ('3 2', '4 1', '4', ''):
        row = aged.town[4]
        reject(aged.text.replace(row, row.rsplit(' ', 2)[0] + ' ' + tail), aged.edits, tail)
    reject(aged.legacy(), aged.edits, 'all deposit columns removed from an order stream')


def counter_expiry(exe, offer, counter):
    # The sale to 21 funds the raise. Suppressing just that sale leaves
    # the same live counter and one deposited coin, but no cash to top up.
    pending = [offer, command(1, 9, 10), command(1, 33, 30, 9, 1)] + counter + wait(8, 2, 4)
    asking = Trace(exe, 2, through(pending, 2) + [show(2, 9)])
    pending += reply(2, 9, asking.choice(2, 9, 'Counter'))
    financed = Trace(exe, 2, through(pending, 2) + [show(2, 33)])
    top_up = reply(2, 33, financed.choice(2, 33, 'Agree'))
    funded = Trace(exe, 2, through(pending, 2) + top_up)
    assert funded.turn(1, 21, 'Buy').peer == 33 and funded.held(2) == (3, 0)
    assert funded.turn(2, 33, 'Agree').price == 2
    no_cash = pending + wait(21, 1, 2) + wait(33, 3, 4) + [(3, 0, 4, 4)]
    limited = Trace(exe, 4, no_cash + [show(2, 33), show(4, 8)] + top_up)
    passed = limited.choice(2, 33, 'PassOrder')
    poor = Trace(exe, 5, no_cash + [show(2, 33)] + top_up +
                 reply(5, 8, limited.choice(4, 8, 'Agree')) + reply(5, 33, passed))
    raise_id = poor.turn(2, 9, 'Counter').serial
    assert poor.menu[2, 33] == {passed: ('PassOrder', 9, 2, 0, 1, raise_id, 4)}
    assert funded.turn(2, 9, 'Counter') == poor.turn(2, 9, 'Counter')
    assert funded.frames[1][33][5] == 2 and poor.frames[1][33][5] == 0
    denial = poor.turn(2, 33, 'Refused')
    assert denial.detail == top_up[0][3]
    poor.corrupt(denial, detail=passed[0])
    poor.corrupt(denial, act='Agree', peer=9, item=2, qty=1, price=2, ref=raise_id, detail=4)
    refunds = [e for e in poor.events.values() if e.act == 'Refund']
    assert [(e.tick, e.peer, e.price, e.qty) for e in refunds] == [(5, 8, 1, 0), (5, 33, 1, 0)]
    assert poor.held(4) == (2, 0) and poor.held(5) == (0, 0)
    assert poor.turn(5, 8, 'Refused').detail == limited.choice(4, 8, 'Agree')[0]
    assert poor.turn(5, 33, 'Refused').detail == passed[0]
    poor.corrupt(refunds[0], act='Wait')
    poor.corrupt(refunds[1], price=2)
    poor.corrupt(refunds[1], ref=refunds[0].ref)
    poor.corrupt(refunds[0], detail=9)


def delivery_expiry(exe, deals, take):
    overdue = Trace(exe, 12, deals + wait(8, 5, 11) + wait(1, 3, 11) +
                    [(5, 0, 4, 8)] + reply(12, 8, take))
    refunds = [e for e in overdue.events.values() if e.act == 'Refund']
    assert [(e.tick, e.peer, e.price, e.qty) for e in refunds] == [(12, 8, 2, 1), (12, 35, 2, 0)]
    assert [e.ref for e in refunds] == [
        overdue.turn(4, 25, 'Drop').serial, overdue.turn(2, 1, 'Agree').serial]
    assert overdue.held(11) == (4, 1) and overdue.held(12) == (0, 0)
    assert overdue.turn(12, 8, 'Refused').detail == take[0]
    assert all(overdue.frames[12][i][5] == overdue.frames[11][i][5] + 2 for i in (8, 35))
    overdue.corrupt(refunds[0], qty=0)
    overdue.corrupt(refunds[0], at=3)


def deadlines(exe, offer, agree):
    # Remote negotiation while closed, assent and pickup on inclusive deadlines.
    delayed = [offer, walk(1, 25), walk(3, 25)] + agree
    closed = (2, 0, 4, 3)
    remote = Trace(exe, 2, through(delayed, 2) + [closed, show(2, 25)])
    raise_later = remote.choice(2, 25, 'Counter')
    delayed += reply(2, 25, raise_later) + reply(3, 8, raise_later)
    deadline = Trace(exe, 4, delayed + [closed, show(4, 8)])
    delayed += reply(4, 8, deadline.choice(4, 8, 'Agree'))
    open_early = Trace(exe, 4, delayed + [(2, 0, 4, 2), show(4, 25)])
    delayed += [closed, show(4, 25)] + reply(4, 25, open_early.choice(4, 25, 'Drop'))
    delayed += [walk(5, 8), walk(6, 8)] + wait(25, 5, 7) + wait(8, 7, 10)
    market = Trace(exe, 8, through(delayed, 8) + [show(8, 25)])
    delayed += reply(8, 25, market.choice(8, 25, 'Drop'))
    last = Trace(exe, 11, delayed + [show(11, 8)])
    edge = Trace(exe, 11, delayed + reply(11, 8, last.choice(11, 8, 'Collect')))
    assert not edge.menu[4, 25] and edge.held(11) == (0, 0)
    assert edge.turn(4, 8, 'Agree') == open_early.turn(4, 8, 'Agree')
    assert edge.turn(2, 25, 'Counter').at != edge.turn(4, 8, 'Agree').at
    edge.turn(2, 8, 'Refused')
    edge.turn(3, 8, 'Refused')
    assert edge.turn(11, 8, 'Collect').ref == edge.turn(8, 25, 'Drop').serial
    edge.corrupt(edge.turn(4, 25, 'Refused'), act='Drop', peer=8, item=2, qty=1,
                 price=2, ref=edge.turn(4, 8, 'Agree').serial, detail=4)


def collateral(exe, delivery, take):
    # A posted request clears on pickup. Only that pickup can back this loan.
    loan = delivery + [(5, 3, 8, 0), command(5, 25, 2), command(6, 8, 8, 25, 2)]
    loan += reply(5, 8, take)
    credit = Trace(exe, 6, loan)
    pickup = credit.turn(5, 8, 'Collect')
    funded = credit.turn(6, 8, 'Loan')
    assert credit.frames[5][8][22] == 0 and funded.ref == pickup.serial and credit.debt[8, 25][0] == 2
    credit.corrupt(funded, ref=pickup.ref)
    credit.corrupt(funded, ref=0)
    masked = Trace(exe, 6, loan + [(6, 1, 25, pickup.serial)])
    assert masked.events[masked.frames[6][8][21]].act == 'LoanRefuse' and (8, 25) not in masked.debt


def consent(exe, offer, listed, route, parcel):
    # A later offer needs new consent, even with the same two people.
    first = listed.choice(1, 25, 'Agree')
    again = [offer] + reply(1, 25, listed.choice(1, 25, 'PassOrder')) + [command(2, 8, 30, 25, 2)]
    reused = Trace(exe, 2, again + [show(2, 25)] + reply(2, 25, first))
    assert reused.turn(2, 25, 'Refused').detail == first[0] and reused.held(2) == (2, 0)
    new = reused.choice(2, 25, 'Agree')
    accepted = Trace(exe, 2, again + reply(2, 25, new)[::-1])
    assent = accepted.turn(2, 25, 'Agree')
    assert assent.price == 2 and assent.ref == accepted.turn(2, 8, 'Order').serial
    assert assent.ref != accepted.turn(1, 8, 'Order').serial
    assert accepted.frames[1] == reused.frames[1]
    reject(accepted.text, again + reply(2, 25, first), 'honoring an earlier offer', assent)

    # A direct instruction can repeat an order during the buyer's cooldown.
    automatic = [row for row in accepted.edits if row[:3] != (2, 5, 8)]
    reject(accepted.text, automatic, 'automatic retry after a pass', accepted.turn(2, 8, 'Order'))

    # Change only the opening price. The stale answer has the right stamp.
    two = command(1, 8, 30, 25, 2)
    changed = Trace(exe, 1, [two, show(1, 8), show(1, 25)] + reply(1, 25, first))
    assert changed.menu[1, 8][two[3], 0] == ('Order', 25, 2, 1, 2, 0, 4)
    full = changed.choice(1, 25, 'Agree')
    assert full[1] == first[1] and full[0] != first[0]
    assert changed.turn(1, 25, 'Refused').detail == first[0] and changed.held(1) == (2, 0)

    # Direct payment and a raise both produce a two-coin parcel. Reuse the
    # raised pickup when even the opening and drop IDs and dates coincide.
    straight = [two, command(2, 8, 10)] + reply(1, 25, full) + route
    ready = Trace(exe, 4, straight + [show(4, 25)])
    straight += reply(4, 25, ready.choice(4, 25, 'Drop'))
    raised = parcel.choice(5, 8, 'Collect')
    crossed = Trace(exe, 5, straight + [(5, 3, 8, 0), show(5, 8)] + reply(5, 8, raised))
    current = crossed.choice(5, 8, 'Collect')
    assert crossed.menu[5, 8][current] == parcel.menu[5, 8][raised]
    assert current[1] == raised[1] and current[0] != raised[0]
    assert crossed.turn(5, 8, 'Refused').detail == raised[0] and crossed.held(5) == (2, 1)
    paid = Trace(exe, 5, straight + [(5, 3, 8, 0)] + reply(5, 8, current))
    assert paid.turn(5, 8, 'Collect').ref == crossed.turn(4, 25, 'Drop').serial
    assert paid.held(5) == (0, 0) and paid.frames[5][25][5] == crossed.frames[5][25][5] + 2
    # The unfilled request gets a gift later that tick. The two buyers
    # finish with the same meal count, but only the fresh pickup paid the cook.
    gift = crossed.turn(5, 32, 'Gift')
    assert gift.peer == 8 and crossed.events[gift.ref].act == 'Ask'
    assert paid.frames[5][8][7] == crossed.frames[5][8][7] == paid.frames[4][8][7] + 1

    # The code alone is current on both ticks. A missing stamp and a saved
    # stamp from the previous tick each produce a genuine refusal.
    late = Trace(exe, 2, [offer, (1, 5, 25, first[0]), show(2, 25)] + reply(2, 25, first))
    now = late.choice(2, 25, 'Agree')
    assert now[0] == first[0] and now[1] != first[1]
    assert all(late.turn(t, 25, 'Refused').detail == first[0] and late.held(t) == (1, 0)
               for t in (1, 2))
    reject(late.text, [*late.edits, (1, 7, 25, first[1])], 'refusing a complete pair',
           late.turn(1, 25, 'Refused'))
    stale = (2, 7, 25, first[1])
    reject(late.text, [e if e != stale else (2, 7, 25, now[1]) for e in late.edits],
           'refusing a refreshed pair', late.turn(2, 25, 'Refused'))

    disabled = Trace(exe, 2, [offer], mode=1024)
    disabled.corrupt(disabled.turn(1, 8, 'Refused'), act='Order', peer=25, item=2,
                     qty=1, price=1, detail=4)
    assert audit(disabled.legacy())[1] == disabled.frames


def cooldown(exe):
    # Keep the cook available after expiry. Which receipt suppresses a retry?
    retry = (wait(25, 18, 22) + wait(31, 18, 19) + [command(18, 8, 7, 31), command(20, 31, 2),
             command(21, 31, 10)] + wait(24, 21, 22) + wait(3, 21, 21))
    base = Trace(exe, 22, retry)
    refund, = [e for e in base.events.values() if e.act == 'Refund']
    assert refund.tick == 21 and refund.ref == base.turn(17, 31, 'Order').serial
    hidden = Trace(exe, 22, retry + [(22, 1, 31, refund.serial)])
    original = Trace(exe, 22, retry + [(22, 1, 31, refund.ref)])
    assert all(base.frames[t] == hidden.frames[t] == original.frames[t] for t in range(22))
    base.turn(22, 31, 'Talk')
    original.turn(22, 31, 'Talk')
    order = hidden.turn(22, 31, 'Order')
    assert order.peer == 25 and hidden.frames[22][31][5] + 1 == original.frames[22][31][5]
    assert base.held(22) == original.held(22) == (0, 0) and hidden.held(22) == (1, 0)
    # Keep the successful retry and its inventories, but hide the opening
    # instead of the refund. The order must fail the cooldown check itself.
    mask, = [e for e in hidden.events.values() if e.act == 'Mask']
    before, after = ('E ' + ' '.join(map(str, e)) for e in (mask, original.events[mask.serial]))
    reject(hidden.text.replace(before, after), original.edits, 'retry during cooldown', order)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        sys.exit('usage: python3 -B test_orders.py TOWN (assertions enabled)')
    check(Path(sys.argv[1]).resolve())
