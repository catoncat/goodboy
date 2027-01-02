"""Replay rooms and food letters alongside the Estuary inventory audit."""
from collections import defaultdict


def distance(a, b):
    return abs(a // 3 - b // 3) + abs(a % 3 - b % 3)


class Doors:
    """One instance per full-detail stream. All receipt inputs are pre-action."""

    def __init__(self, opening, mode, closed, missed):
        self.mode, self.closed, self.missed = mode, closed, missed
        self.tick = 0
        self.site = [p[1] for p in opening]
        self.lots = sorted(range(40), key=self.site.__getitem__)
        self.trade = [p[3] for p in opening]
        self.hunger = [p[12] for p in opening]
        self.strain = [p[13] for p in opening]
        for i, p in enumerate(opening):
            assert 0 <= p[1] == p[2] < 9 and p[3] == i % 8 and p[21:23] == [0, 0], p
            assert min(p[5:12]) >= 0 and p[5] <= 7 and 0 <= p[12] < 5 and 0 <= p[13] < 4, p
        self.stays, self.hosts = {}, set()
        self.posts = [0] * 40
        self.mail, self.readers, self.claimed, self.trips = {}, {}, set(), {}
        self.contact, self.policy = {}, {}
        self.talk, self.help, self.gave = (defaultdict(list) for _ in range(3))
        self.reply = self.follow = None
        self.due = set()
        self.ends = [0] * 40

    def home(self, i):
        return self.stays[i].at if i in self.stays else self.site[i]

    def begin(self, e, events, pos, stock):
        t = e.tick
        assert t == self.tick + 1 and not self.due and not self.reply and not self.follow, e
        self.tick = t
        self.before, self.actions = e.serial - 1, {}
        for i, ref in enumerate(self.posts):
            self.hunger[i] = min(16, self.hunger[i] + 1)
            if ref and (events[ref].tick + 5 <= t or stock[i][2]):
                self.posts[i] = 0
        for i, x in list(self.mail.items()):
            if t == x.tick + 5:
                if not self.readers.pop(i):
                    self.due.add(('Unread', 40, i, x.detail - 2, 2, 1, 0, x.serial, x.peer))
                del self.mail[i]
                self.claimed.discard(i)
        for i, x in self.stays.items():
            expired = t >= x.tick + 16
            tired = self.strain[i] >= 6 or t % 8 == 0
            if expired or (tired and distance(pos[i], self.site[i]) < distance(pos[i], x.at)):
                self.due.add(('MoveOut', i, x.peer, pos[i], 0, 0, 0, x.serial, int(expired)))

    def bid(self, e, pos, stock):
        i, j, at, t = e.who, e.peer, e.at, e.tick
        assert not self.mode & (64 | 256) and self.closed[at] <= t, e
        assert i < 40 and i not in self.stays and i not in self.hosts and 6 <= self.strain[i] < 9, e
        steps = distance(at, self.site[i])
        price = min(steps - 1, stock[i][0] - (stock[i][2] == 0))
        assert price > 0 and (e.item, e.qty, e.price, e.ref) == (0, 16, price, 0), e
        # A funded traveler with a faster open ferry would not be walking.
        if at in (6, 8) and max(self.closed[6], self.closed[8]) <= t:
            assert distance(14 - at, self.site[i]) + 1 >= steps, e
        for offset in range(40):
            lot = (t + i + offset) % 40
            owner = self.lots[lot]
            if (self.site[owner] == pos[owner] == at and owner not in self.stays
                    and owner not in self.hosts):
                break
        else:
            raise AssertionError(e)
        assert (j, e.detail) == (owner, lot) and i != j, e
        reason = (1 if self.strain[j] >= 6 else 2 if self.hunger[j] >= 8 else
                  3 if price < 1 + (stock[j][0] >= 2) else 0)
        self.reply = (('RoomNo', j, i, at, 0, 16, price, e.serial, reason) if reason else
                      ('MoveIn', i, j, at, 0, 16, price, e.serial, lot))

    def recall(self, book, i, j):
        until, bits = self.policy.get(i, (0, 0))
        if (self.mode ^ (bits if self.tick < until else 0)) & 1:
            return None
        return next((x for x in reversed(book.get((i, j), ())) if x.serial != self.missed.get(i)), None)

    def ask(self, e, pos, stock):
        i, at = e.who, e.at
        assert i < 40 and (e.item, e.qty, e.price) == (2, 1, 0), e
        injected = e.detail == 1
        assert injected or not self.posts[i], e
        quoted = any(j != i and pos[j] == at and stock[j][2] >= 2 - (self.trade[j] == 1)
                     for j in range(40))
        if injected or self.mode & (64 | 128) or i in self.mail or stock[i][1] or stock[i][4] or quoted:
            assert (e.peer, e.ref, e.detail) == (i, 0, int(injected)), e
        else:
            j = self.contact.get(i)
            proof = self.recall(self.talk, i, j)
            if proof and pos[j] != at and 1 <= distance(proof.at, at) <= 2:
                address = j, proof.serial, proof.at
            else:
                address = 40, 0, 3 if distance(at, 3) == 1 else 4
            assert (e.peer, e.ref, e.detail - 2) == address, e
            self.mail[i], self.readers[i] = e, set()
        self.posts[i] = e.serial

    def read(self, e, pos):
        i, j, t = e.who, e.peer, e.tick
        assert i < 40 and i not in self.trips and self.closed[e.at] <= t, e
        assert j in self.mail and j not in self.claimed and i not in self.readers[j], e
        x = self.mail[j]
        assert i != j and pos[j] != e.at and x.peer in (i, 40) and self.missed.get(i) != x.serial, e
        assert x.tick + distance(x.at, e.at) <= t < x.tick + 5, e
        assert e[5:] == (x.detail - 2, 2, 1, 0, x.serial, x.at), e
        self.readers[j].add(i)
        self.trips[i] = self.follow = e  # Provisional until the next receipt.

    def errand(self, e, events, pos, stock, first):
        i, j, t = e.who, e.peer, e.tick
        assert i in self.trips and e.ref == self.trips[i].serial, e
        x = events[self.trips[i].ref]
        d = distance(e.at, x.at)
        gift = self.recall(self.gave, i, x.who)
        why = (4 if self.missed.get(i) == e.ref else 1 if stock[i][2] <= 1 else
               2 if t + d >= x.tick + 5 else 3 if gift and gift.tick + 16 > t else 0)
        if e.act == 'Rest':
            assert not why and i == j and d > 0 and e.item == e.qty == e.price == 0, e
            assert e.detail == 9 and not self.mode & 2048 and self.strain[i] + d >= 9, e
            if first:
                self.claimed.add(x.who)
            return
        if e.act in ('Walk', 'Ferry'):
            assert not why and i == j and e.detail == 9 and e.item == x.at, e
            assert distance(e.qty, x.at) + (e.act == 'Ferry') < d, e
            if e.act == 'Walk':
                assert e.price == 0, e
            if first:
                self.claimed.add(x.who)  # Even an abandoned claim stays closed.
            return
        del self.trips[i]
        assert j == x.who and (e.item, e.qty, e.price) == (2, 1, 0), e
        if e.act == 'PassMail':
            assert e.detail == why and (first or why), e
            return
        assert not why and d == 0 and e.detail == x.serial, e
        assert (e.act == 'OfferAid') == (pos[j] == x.at), e
        if e.act == 'OfferAid':
            s = stock[j]
            needs = (self.posts[j] == x.serial and self.hunger[j] >= 6 and s[0] < 2
                     and not (s[1] or s[2] or s[4]))
            self.reply = ('Consent' if needs else 'DeclineAid', j, i, x.at, 2, 1, 0, e.serial, x.serial)

    def gift(self, e, stock, consent):
        i, j = e.who, e.peer
        assert i < 40 and j < 40 and i != j and (e.item, e.qty, e.price) == (2, 1, 0), e
        if e.detail == 0:
            help_from = self.recall(self.help, i, j)
            prev = self.recall(self.gave, i, j)
            assert help_from and e.ref == help_from.serial and stock[i][2] > 1, e
            assert not prev or prev.tick + 32 <= e.tick, e
        elif e.detail == 1:
            assert e.ref and e.ref == self.posts[j] and self.missed.get(i) != e.ref, e
        elif not consent:
            # The player can also give directly, with no request or reference.
            assert e.detail == 2 and not e.ref, e
            assert not self.posts[j] or self.missed.get(i) == self.posts[j], e
        self.posts[j] = 0
        self.gave[i, j].append(e)
        self.help[j, i].append(e)

    def receipt(self, e, events, pos, stock, move):
        """Return True only when this module fully handles the receipt."""
        r, t, a, i, j, at, k, n, cost, ref, detail = e
        if t != self.tick:
            self.begin(e, events, pos, stock)
        self.last = r
        reply, follow = self.reply, self.follow
        self.reply = self.follow = None
        if reply or a in ('MoveIn', 'RoomNo', 'Consent', 'DeclineAid'):
            assert e[2:] == reply, (e, reply)
        first = follow and follow.act == 'Read'
        if first:
            assert a in ('Walk', 'Ferry', 'Rest', 'PassMail') and i == follow.who and ref == follow.serial, e
        elif follow:
            home = self.site[follow.peer]
            assert (a, i, j, k, cost, ref, detail) == ('Walk', follow.peer, follow.peer, home, 0, 0, 2), e
            assert distance(n, home) < distance(at, home), e

        if a in ('MoveOut', 'Unread'):
            assert e[2:] in self.due, e
            self.due.remove(e[2:])
            if a == 'MoveOut':
                del self.stays[i]
                self.hosts.remove(j)
            self.before = r
            return True
        if a == 'RoomBid':
            self.bid(e, pos, stock)
            return True
        if a == 'RoomNo':
            self.follow = e
            return True
        if a == 'MoveIn':
            move(i, j, 0, cost)
            self.stays[i] = e
            self.hosts.add(j)
        elif a == 'Ask':
            self.ask(e, pos, stock)
            if detail == 1:
                self.before = r
                return True
        elif a == 'Read':
            self.read(e, pos)
            return True
        elif a in ('PassMail', 'OfferAid', 'Away') or (
                a in ('Walk', 'Ferry', 'Rest') and (detail == 9 or ref and events[ref].act == 'Read')):
            self.errand(e, events, pos, stock, first)
            if a in ('PassMail', 'OfferAid'):
                return True
        elif a == 'Consent':
            self.reply = ('Gift', j, i, at, 2, 1, 0, r, 2)
            return True
        elif a == 'Gift':
            self.gift(e, stock, reply)
        if a in ('MoveIn', 'Ask', 'Away', 'DeclineAid', 'Gift') or (
                a in ('Walk', 'Ferry', 'Rest') and (follow or detail == 9)):
            actor = j if a == 'DeclineAid' else i
            assert actor not in self.actions, e
            self.actions[actor] = r
            if a not in ('Gift', 'Walk', 'Ferry', 'Rest'):
                return True

        # Observe existing actions before the inventory audit applies them.
        if a == 'Supper':
            host, guest = detail, i+j-detail
            self.contact[i], self.contact[j] = j, i
            for eater in [guest, host][:n]:
                self.hunger[eater] = max(0, self.hunger[eater] - 6)
                self.posts[eater] = 0
        if a in ('Talk', 'News'):
            assert i < 40 and j < 40, e
            self.contact[i], self.contact[j] = j, i
            self.talk[i, j].append(e)
            self.talk[j, i].append(e)
        elif a == 'Reconsider':
            self.policy[j] = t + n, detail
        elif a in ('Buy', 'Borrow', 'Bargain') and (k == 2 or stock[i][2]):
            self.posts[i] = 0
        elif a == 'Refuse' and stock[j][2]:
            self.posts[j] = 0
        elif a == 'Eat':
            self.hunger[i] = max(0, self.hunger[i] - 6)
        elif a == 'Rest':
            self.strain[i] = max(0, self.strain[i] - (9 if at == self.home(i) else 6))
        elif a == 'Tea':
            self.strain[i] = max(0, self.strain[i] - 5)
        elif a == 'Study':
            self.strain[j] += 1
        elif a in ('Walk', 'Cook', 'Carve', 'BakeShift'):
            self.strain[i] += 1
        elif a in ('Gather', 'Shift'):
            self.strain[i] += 2
            if a == 'Shift':
                self.help[j, i].append(e)
        return False

    def person(self, tick, p):
        i = p[0]
        assert tick == self.tick and not self.due and not self.reply and not self.follow, (tick, self.due)
        assert (p[2], p[3], p[12], p[13], p[22]) == (
            self.home(i), self.trade[i], self.hunger[i], self.strain[i], self.posts[i]), (tick, p)
        self.ends[i] = p[21]
        assert self.actions.get(i, p[21]) == p[21], (tick, i, self.actions.get(i), p[21])
        if i == 39:
            start = (tick - 1) % 40
            turns = [self.before] + self.ends[start:] + self.ends[:start]
            assert all(a < b for a, b in zip(turns, turns[1:])) and turns[-1] == self.last, (tick, turns)
