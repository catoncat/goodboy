"""Check Estuary meal promises against pre-action positions and inventories."""
from collections import defaultdict, deque
from dataclasses import dataclass

ACTIONS = {'Order', 'Counter', 'Agree', 'PassOrder', 'Drop', 'Collect', 'Dispute', 'Refund'}
MARKET, TOWN, MEAL = 4, 40, 2
ORDER_CODE = 30_000_000


def menus(text):
    """Index the order rows by turn. Wait names the owner of each menu."""
    result = {}
    owner = None
    for line in text.splitlines():
        if line.startswith('T '):
            tick = int(line.split()[1]) + 1
            owner = None
        elif line.startswith('M '):
            row = line.split()
            act, code = row[2], int(row[1])
            if act == 'Wait':
                owner = tick, int(row[3])
                assert owner not in result, row
                result[owner] = {}
            if act not in ACTIONS and code < ORDER_CODE:
                continue
            assert owner and act in ACTIONS and act != 'Refund', row
            assert len(row) == (9 if act == 'Order' else 10), row
            stamp = 0 if act == 'Order' else int(row[9])
            assert 0 < code < 2**32 and 0 <= stamp < 2**32, row
            assert (stamp == 0) == (act == 'Order'), row
            assert (code, stamp) not in result[owner], row
            result[owner][code, stamp] = (act, *map(int, row[3:9]))
    return result


def commands(edits):
    """Keep both words, including an absent stamp. Either edit can come first."""
    words = {}
    for t, kind, i, value in edits:
        if kind in (5, 7):
            pair = words.setdefault((t, i), [0, 0])
            slot = int(kind == 7)
            assert 1 <= t <= 736 and 0 <= i < TOWN, (t, i)
            assert 0 < value < 2**32 and not pair[slot], (t, kind, i, value)
            pair[slot] = value
    assert all(code for code, _ in words.values())
    return {key: tuple(pair) for key, pair in words.items()}


@dataclass
class Deal:
    order: tuple
    head: tuple

    @property
    def held(self):
        # A counter changes the quote, not the amount already deposited.
        return self.order.price if self.head.act == 'Counter' else self.head.price

    @property
    def deadline(self):
        return self.order.tick + (3 if self.head.act in ('Order', 'Counter') else 10)

    def reply(self, tick, op):
        # Identify a price path by the opening deposit and the current quote.
        # A raise is distinct from opening directly at two.
        first, head = self.order, self.head
        path = {(1, 1): 0, (2, 2): 1, (1, 2): 2}[first.price, head.price]
        pair = 5 * first.who + first.peer // 8
        age = tick - head.tick if head.act == 'Drop' else 0
        slot = op - 30 + age
        code = slot * 100_000_000 + head.serial * 600 + pair * 3 + path
        # Even while negotiating, the stamp counts down to the delivery deadline.
        stamp = first.serial * 11_000 + tick * 11 + (first.tick + 10 - tick)
        return code, stamp


class Orders:
    """One ledger per stream. The same live deal binds both people in either role."""

    def __init__(self, doors, other, text, edits):
        assert len(other) in (23, 25) and other[23:] in ([], [0, 0]), other
        self.doors, self.extended = doors, len(other) == 25
        self.live = {}
        self.failed = defaultdict(list)
        # Receipts omit the stamp and do not distinguish manual from automatic
        # orders. Use the supplied interventions when that evidence is available.
        self.known = edits is not None
        self.commands = commands(edits or ())
        listed = menus(text) if '\nM ' in text else {}
        if self.known:
            assert listed.keys() == {(t, i) for t, kind, i, _ in edits if kind == 6}
        self.turns = {}
        wanted = listed.keys() | {key for key, pair in self.commands.items() if pair[0] >= ORDER_CODE}
        if wanted:
            # Menus precede the tick's receipts. A person's turn can end with
            # another person's answer, so use the frame's final receipt ID.
            for line in text.splitlines():
                if line.startswith('T '):
                    t = int(line.split()[1])
                elif line.startswith('P '):
                    p = line.split()
                    key = t, int(p[1])
                    if key in wanted:
                        self.turns[int(p[22])] = key, listed.get(key)
            assert len(self.turns) == len(wanted)
        self.tick, self.due, self.refunding = 0, deque(), False
        self.paid, self.late, self.trades = (defaultdict(list) for _ in range(3))

    def deals(self):
        return (x for i, x in self.live.items() if x.order.who == i)

    @property
    def held(self):
        return sum(x.held for x in self.deals())

    def frame(self, tick, other, stock):
        assert tick == self.tick and not self.due and other[4] == self.doors.mode, tick
        meals = sum(x.head.act == 'Drop' for x in self.deals())
        assert stock[TOWN][0] >= self.held and stock[TOWN][MEAL] == meals, tick
        tail = [self.held, meals] if self.extended else []
        assert len(other) == 23 + len(tail) and other[23:] == tail, (tick, other[23:], tail)

    def collateral(self, e):
        # Only completed pickups count as purchases. Repayment and help take
        # precedence, subject to the lender's own mask and memory policy.
        i, j = e.who, e.peer
        if e.act in ('Loan', 'Borrow', 'Bargain'):
            recall = self.doors.recall
            paid, late = recall(self.paid, j, i), recall(self.late, j, i)
            proof = paid or recall(self.doors.help, j, i) or recall(self.trades, j, i)
            if late and (not paid or late.serial > paid.serial):
                proof = None
            assert e.ref == (proof.serial if proof else 0), e
            assert e.act != 'Loan' or proof or e.qty == 1, e
        if e.act == 'Late':
            self.late[j, i].append(e)
        elif e.act == 'Repay' or (e.act == 'Setoff' and not e.detail):
            self.paid[j, i].append(e)
        elif e.act == 'Collect' or (e.act in ('Buy', 'Borrow', 'Bargain') and e.price):
            self.trades[i, j].append(e)
            self.trades[j, i].append(e)

    def handoff(self, i, stock, tick):
        """Who can head to the counter, and how would an attempt there end?"""
        if i not in self.live or self.doors.closed[MARKET] > tick:
            return None
        x = self.live[i]
        if x.head.act == 'Agree' and i == x.order.peer and stock[i][MEAL]:
            return 'Drop'
        if x.head.act == 'Drop' and i == x.order.who:
            return 'Collect' if tick <= x.head.tick + 3 else 'Dispute'
        return None

    def options(self, i, pos, stock, tick):
        """Legal commands and their receipt payloads, independent of policy scores."""
        choices = {}
        x = self.live.get(i)

        def add(op, act, peer, price, ref=0):
            pair = (ORDER_CODE + peer * 10_000 + price, 0) if op == 30 else x.reply(tick, op)
            choices[pair] = act, peer, MEAL, int(act != 'PassOrder'), price, ref, MARKET

        if not self.extended or self.doors.mode & (64 | 1024):
            return choices
        cash = stock[i][0]
        if x is None:
            if self.doors.closed[MARKET] <= tick:
                for j, trade in enumerate(self.doors.trade):
                    if j != i and trade == 1 and pos[j] == pos[i] and j not in self.live:
                        for price in range(1, min(2, cash) + 1):
                            add(30, 'Order', j, price)
            return choices

        h = x.head
        if h.act in ('Order', 'Counter') and i == h.peer:
            add(32, 'PassOrder', h.who, x.held, h.serial)
            if cash >= h.price - x.held:
                add(31, 'Agree', h.who, h.price, h.serial)
            if i == x.order.peer and h.price == 1:
                add(33, 'Counter', h.who, 2, h.serial)
        action = self.handoff(i, stock, tick)
        if action and pos[i] == MARKET:
            drop = action == 'Drop'
            add(34 if drop else 35, action, x.order.who if drop else x.order.peer, x.held, h.serial)
        return choices

    def check_turn(self, e, pos, stock):
        """Check the listing and the command before the final receipt moves goods."""
        if e.serial not in self.turns:
            return
        (tick, i), listed = self.turns[e.serial]
        assert e.tick == tick, e
        pair = self.commands.get((tick, i))
        options = self.options(i, pos, stock, tick)
        if listed is not None:
            assert listed == options, (tick, i, listed, options)
        if pair and pair[0] >= ORDER_CODE:
            expected = options.get(pair, ('Refused', i, 0, 0, 0, 0, pair[0]))
            assert e.who == i and (e.act, e.peer, *e[6:]) == expected, e

    def receipt(self, e, events, pos, stock, move, change):
        r, t, a, i, j, at, k, n, price, ref, detail = e
        d = self.doors
        if t != self.tick:
            assert not self.due, e
            self.tick, self.refunding = t, False
            self.due.extend(sorted(x.order.who for x in self.deals() if t > x.deadline))

        # The clock runs after edits, late notices, mail and rooms, before
        # council spending or any resident turn. Refund in buyer index order.
        if a == 'Refund':
            assert self.due and j == self.due[0] and not d.due, e
            self.due.popleft()
            x = self.live[j]
            assert e[3:] == (TOWN, j, MARKET, MEAL, int(x.head.act == 'Drop'),
                             x.held, x.head.serial, x.order.peer), e
            self.refunding, d.before = True, r
            self.close(x, e, move, change)
            return True
        setup = a in ('Change', 'Mask', 'Invite', 'Reconsider', 'Late', 'Unread', 'MoveOut') or (
            a == 'Ask' and detail == 1)
        assert not self.due or setup, e
        assert not self.refunding or not setup, e

        linked = ref and events[ref].act in ACTIONS
        if a == 'Rest' and (linked or detail == 11):
            assert not d.mode & 2048 and self.handoff(i, stock, t), e
            assert ref == self.live[i].head.serial, e
            assert (i, at, k, n, price, detail) == (j, pos[i], 0, 0, 0, 11), e
            return False
        travel = a in ('Walk', 'Ferry') and (detail == 11 or linked)
        refused = a == 'Refused' and detail >= ORDER_CODE
        if a not in ACTIONS and not travel and not refused:
            assert not linked or a in ('Mask', 'Loan', 'Borrow', 'Bargain'), e
            self.collateral(e)
            return False

        assert i < TOWN and i not in d.actions and pos[i] == at, e
        d.actions[i] = r  # Doors checks this against the rotating turn's final receipt.
        if travel:
            assert self.handoff(i, stock, t) and at != MARKET and ref == self.live[i].head.serial, e
            # Both ferry landings are equally far from the market.
            vertical = (i + (t + 7) // 8) % 2
            if at // 3 != 1 and (vertical or at % 3 == 1):
                dest = at + (3 if at < 3 else -3)
            else:
                dest = at + (1 if at % 3 == 0 else -1)
            assert (a, j, k, n, price, detail) == ('Walk', i, MARKET, dest, 0, 11), e
            return False  # The ordinary movement audit applies this step.

        pair = self.commands.get((t, i))
        if refused:
            assert (j, k, n, price, ref) == (i, 0, 0, 0, 0), e
            assert not self.known or pair and pair[0] == detail, e
            return False
        assert not pair or pair[0] >= ORDER_CODE, e
        assert (a, j, k, n, price, ref, detail) in self.options(i, pos, stock, t).values(), e
        if a == 'Order':
            if self.known and not pair:
                failure = d.recall(self.failed, i, j)
                assert not failure or t >= failure.tick + 12, e
            move(i, TOWN, 0, price)
            self.live[i] = self.live[j] = Deal(e, e)
        else:
            x = self.live[i]
            if a in ('PassOrder', 'Collect', 'Dispute'):
                self.close(x, e, move, change)
                self.collateral(e)
            else:
                if a == 'Agree':
                    move(x.order.who, TOWN, 0, price - x.held)
                elif a == 'Drop':
                    move(i, TOWN, MEAL, 1)
                x.head = e
        return True

    def close(self, x, e, move, change):
        success = e.act == 'Collect'
        buyer, cook = x.order.who, x.order.peer
        del self.live[buyer], self.live[cook]
        move(TOWN, cook if success else buyer, 0, x.held)
        if success:
            move(TOWN, buyer, MEAL, 1)
            self.doors.posts[buyer] = 0
        else:
            self.failed[buyer, cook].append(e)
            if x.head.act == 'Drop':
                change(TOWN, MEAL, -1)  # Expired food is discarded.
