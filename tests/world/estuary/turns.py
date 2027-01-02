#!/usr/bin/env python3
"""Independent acceptance cases for one-turn choices and their visible menus."""
import json
import subprocess
import sys
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parent
from replay import audit

SPEC = json.loads((ROOT / "forks.json").read_text())
E = namedtuple("Receipt", "id tick act who peer at item qty price ref detail")
P = namedtuple("Person", "id place home trade craft coins grain food wood fish tea tools "
                        "hunger strain eaten worked social sleep bad travel notes turn post offer mentor patron")
Frame = namedtuple("Frame", "town people setup slots")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def match(obj, fields):
    for key, wanted in fields.items():
        got = getattr(obj, key)
        check(got == wanted, f"{type(obj).__name__} {obj.id} {key}: expected {wanted}, got {got}")


def output(exe, args):
    args = [*args[:2], args[2] | 64, *args[3:]]
    result = subprocess.run([exe, *map(str, args)], capture_output=True, text=True, timeout=5)
    check(result.returncode == 0, f"{args} exited {result.returncode}: {result.stderr[:200]}")
    return result.stdout


def read(text, args):
    # Give both checks the same stable state prefixes. Receipts stay complete.
    rows = [line.split() for line in text.splitlines()]
    for row in rows:
        if row[0] == "T":
            del row[28:]
        elif row[0] == "P":
            del row[1 + len(P._fields):]
    try:
        _, _, debt = audit("\n".join(" ".join(row) for row in rows))
    except (AssertionError, ValueError, IndexError, KeyError) as err:
        raise ValueError(f"replay failed for {args}: {err}") from err
    lines = iter(rows)
    frames, count = [], 0
    for tick in range(args[1] + 1):
        # Only public edits have receipts before the rotating seats begin.
        edits = sum(t == tick and kind < 5 for t, kind in zip(args[4::4], args[5::4]))
        events = []
        while True:
            tag, *v = next(lines, [""])
            if tag == "T":
                break
            check(tag == "E", f"expected receipt or town at tick {tick}")
            e = E(int(v[0]), int(v[1]), v[2], *map(int, v[3:]))
            count += 1
            check(e.id == count and e.tick == tick and 0 <= e.ref < count, f"bad sequence {e}")
            events.append(e)
        town = list(map(int, v))
        check(len(town) == 27 and town[:2] == [tick, count] and town[8] == (args[2] | 64), "bad town header")
        people = []
        for i in range(40):
            tag, *v = next(lines, [""])
            p = P(*map(int, v))
            check(tag == "P" and p.id == i and min(p) >= 0 and max(p.turn, p.post, p.offer) <= count,
                  f"bad resident {i} at tick {tick}")
            people.append(p)
        check(sum(p.coins for p in people) + town[3] == town[2] and
              (not frames or frames[0].town[2] == town[2]), "coin conservation failed")
        slots = {}
        cursor = edits
        if tick:
            for k in range(40):
                i = (tick - 1 + k) % 40
                end = people[i].turn - frames[-1].town[1]
                check(cursor < end <= len(events), f"bad end of slot {i} at tick {tick}")
                slots[i] = events[cursor:end]
                cursor = end
        check(cursor == len(events), "receipts outside the round")
        frames.append(Frame(town, people, events[:edits], slots))
    check(next(lines, None) is None, "trailing output")
    return frames, debt


def change(people, i, add=None, put=None):
    p = people[i]
    fields = {k: getattr(p, k) + v for k, v in (add or {}).items()}
    people[i] = p._replace(**fields, **(put or {}))


def one(f, i, **fields):
    events = f.slots[i]
    check(len(events) == 1, f"expected one action for {i}, got {[e.act for e in events]}")
    match(events[0], {"who": i, **fields})
    return events[0]


def loan(events, people, i, j, amount):
    # The blind case allows either answer. Check the actual receipt protocol
    # and derive the monetary and notebook effects from that answer.
    ask, answer = events
    match(ask, dict(act="AskLoan", who=i, peer=j, at=people[i].place,
                    item=0, qty=amount, price=0, ref=0, detail=0))
    if answer.act == "Loan":
        match(answer, dict(who=i, peer=j, qty=amount, price=0, item=0, detail=amount))
        change(people, i, {"notes": 1, "coins": amount})
        change(people, j, {"notes": 1, "coins": -amount})
    else:
        match(answer, dict(act="LoanRefuse", who=j, peer=i, qty=amount, price=0,
                           item=0, ref=ask.id, detail=0))
        change(people, i, {"notes": 1})


def verify(c, base, run):
    t, kind, i, packed = c["quad"]
    j = packed // 10000 % 100
    f = base[t]
    check(kind == 5 and 1 <= packed // 1000000 <= 10 and j < 40, "invalid case")
    old = one(f, i, act=c["old"])
    people, town = f.people.copy(), f.town.copy()
    affected = {i}
    consequence = c.get("consequence")
    if consequence == "no_hire":
        job = one(f, 39, act="Shift", peer=0, qty=2, price=2, ref=old.id)
        check(job.item == 1 and f.people[0].craft == 1, "wrong farm control")
        change(people, 0, {"coins": 2, "worked": 1, "strain": 2, "notes": -1})
        change(people, 39, {"coins": -2, "grain": 1}, {"patron": 40})
        affected.add(39)
    elif consequence == "no_sale":
        match(old, {"peer": 1, "item": 2, "qty": 1, "price": 2})
        one(base[2], 1, act="BakeOrder")
        change(people, 7, {"coins": 2, "food": -1, "notes": -1})
        change(people, 1, {"coins": -2, "food": 1, "notes": -1})
        match(people[7], {"food": 0})
        match(people[1], {"food": 4})
    else:
        # Last seat: invert only the known automatic action. Keep all earlier interactions.
        check(i == (t - 2) % 40, "expected final seat")
        if old.act == "Eat":
            change(people, i, {"food": 1, "eaten": -1}, {"hunger": base[t-1].people[i].hunger + 1})
        else:
            check(old.act == "Walk", "unsupported control action")
            change(people, i, {"travel": -1, "strain": -1}, {"place": old.at})
    match(people[i], c.get("before", {}))
    match(people[j], c.get("peer_before", {}))
    if "pool" in c:
        site, before, after = c["pool"]
        check(town[18 + site] == before, f"control stock {town[18 + site]} != {before}")
        town[18 + site] = after
    if c["control"] == "tuition":
        bid, debt = base[1].slots[0]
        match(bid, {"act": "Bid", "peer": 25, "price": 0})
        match(debt, {"act": "Borrow", "who": 0, "peer": 25, "detail": 1})
        one(base[1], 21, act="Study", peer=0)
        check(people[0].coins >= 1 and people[25].place != people[0].place, "repayment setup")
    if c["control"] == "shift":
        order = one(base[2], 1, act="BakeOrder", at=3)
        check(base[2].people[1].offer == order.id, "order must still be live")
    if c["id"] == "seller-departed":
        match(base[0].people[j], {"place": 3})
        one(f, j, act="Walk", at=3, qty=4)
    if c["id"] == "buy-after-seller-eats":
        match(base[0].people[j], {"food": 5})
    g = run[t]
    check(run[:t] == base[:t] and g.setup == f.setup, "history or mayoral edits changed")
    for k in f.slots.keys() - affected:
        check(g.slots[k] == f.slots[k], f"unexpected change in slot {k} at tick {t}")
    if consequence == "no_hire":
        one(g, 39, act="Gather", at=0, item=1, qty=1, price=0)
    if "principal" in c:
        loan(g.slots[i], people, i, j, c["principal"])
        town[1] += 1
        change(people, i, {"turn": 1})
    else:
        chosen = one(g, i, **c["event"])
        check(chosen.at == old.at, "action in wrong location")
        if chosen.act == "Refused":
            match(chosen, dict(peer=i, item=0, qty=0, price=0, ref=0, detail=packed))
        if "link" in c:
            match(chosen, {"ref": order.id if c["link"] == "BakeOrder" else debt.id})
    for k, prefix in ((i, ""), (j, "peer_")):
        change(people, k, c.get(prefix + "add"), c.get(prefix + "set"))
    check(town == g.town, f"unexpected town state at tick {t}")
    for p, actual in zip(people, g.people):
        match(actual, p._asdict())
    for actor, act in c.get("next", {}).items():
        one(run[t+1], int(actor), act=act)


# Fixed expectations at two independently chosen seats. Each row contains
# code, action, peer, item, quantity, price, reference and detail in wire order.
Offer = namedtuple("Offer", "code act peer item qty price ref detail", defaults=(0,) * 5)


def walks(i, steps):
    return [Offer(1_000_000 + dst, "Walk", i, dst, step)
            for dst, step in enumerate(steps) if step is not None]


def visits(j):
    peer = j * 10_000
    return [Offer(8_000_000 + peer + n, "Credit", j, 0, n) for n in (1, 2, 3)] + [
        Offer(7_000_000 + peer, "Gift", j, 2, 1, detail=2),
        Offer(11_000_000 + peer, "Talk", j, 0, 1),
    ]


# Farmer 0 posts job 1 before worker 2 acts. The worker has fish but no cash.
FIELD = [
    *walks(2, [None, 1, 1, 3, 3, 3, 3, 3, 3]),
    Offer(2_000_000, "Eat", 2, 2, 1), Offer(3_000_000, "Gather", 2, 1, 1),
    Offer(4_000_000, "Cook", 2, 4, 1), Offer(10_000_000, "Wait", 2),
    Offer(20_000_000, "Rest", 2), Offer(16_000_000, "Ask", 2, 2, 1),
    Offer(5_000_000, "Apply", 0, 0, 1, 2, 1), *visits(0),
    Offer(21_340_002, "Shop", 34, 2, 1, 0, 0, 2), *visits(34),
]

# Baker 1 gave 2 a meal at landing 8. Resident 23 spoke to 1 last round.
LANDING = [
    *walks(1, [7, 7, 5, 7, 7, 5, 7, 7, None]),
    Offer(2_000_000, "Eat", 1, 2, 1), Offer(4_000_000, "Cook", 1, 1, 1),
    Offer(10_000_000, "Wait", 1), Offer(20_000_000, "Rest", 1),
    Offer(16_000_000, "Ask", 1, 2, 1), Offer(18_000_000, "Ferry", 1, 6, 6, 1),
    Offer(6_020_004, "Shop", 2, 4, 1, 1, 0, 1), *visits(2),
    Offer(6_230_000, "Shop", 23, 2, 1, 2, 0, 2),
    Offer(21_230_001, "Shop", 23, 2, 1, 1, 0, 2),
    Offer(21_230_002, "Shop", 23, 2, 1, 0, 0, 2), *visits(23),
]


def expected_slot(m, actor, at, tick, serial, grants):
    # Direct acts reproduce the offer. Proposals have distinct answers.
    e = E(serial, tick, m.act, actor, m.peer, at, *m[3:])
    if m.act == "Apply":
        return [e._replace(act="Shift", item=1, qty=3)]
    if m.act == "Talk":
        if m.peer == 23:
            return [e._replace(act="Busy", who=23, peer=actor, qty=0)]
        return [e._replace(qty=0, detail=3 if actor == 2 else 2)]
    if m.act == "Credit":
        ask = e._replace(act="AskLoan")
        if m.code in grants:
            reply = e._replace(id=serial+1, act="Loan", ref=grants[m.code], detail=m.qty)
        else:
            reply = e._replace(id=serial+1, act="LoanRefuse", who=m.peer, peer=actor, ref=serial)
        return [ask, reply]
    if m.act == "Shop":
        if m.price == m.detail:
            return [e._replace(act="Buy", detail=0)]
        if m.code == 21_230_001:
            reply = e._replace(id=serial+1, act="Borrow", detail=1)
        else:
            reply = e._replace(id=serial+1, act="Refuse", who=m.peer, peer=actor, ref=serial)
        return [e._replace(act="Bid"), reply]
    return [e]


def sweep(exe, args, actor, at, offers, grants):
    tick = args[1]
    plain = output(exe, args)
    base, _ = read(plain, args)
    listed = output(exe, args + [tick, 6, actor, 0])
    # The menu precedes this round's receipts. Everything else, including
    # future columns, must match the text produced without a query.
    first = f"E {base[tick-1].town[1] + 1} {tick} "
    prefix, suffix = plain.split(first, 1)
    check(listed.startswith(prefix) and listed.endswith(first + suffix), "query changed the run")
    rows = listed[len(prefix):-(len(first) + len(suffix))].splitlines(keepends=True)
    check(len(rows) == len(offers), f"expected {len(offers)} offers, got {len(rows)}")
    check(len({m.code for m in offers}) == len(offers), "duplicate code")
    for line, m in zip(rows, offers):
        wanted = "M " + " ".join(map(str, m)) + "\n"
        check(line == wanted, f"expected {wanted.strip()}, got {line.strip()}")

    f = base[tick]
    serial = f.slots[actor][0].id
    for m in offers:
        fork = args + [tick, 5, actor, m.code]
        run, debt = read(output(exe, fork), fork)
        g = run[tick]
        check(run[:tick] == base[:tick] and g.setup == f.setup, f"{m.code} changed history")
        for i in f.slots:
            if i == actor:
                break
            check(g.slots[i] == f.slots[i], f"{m.code} changed earlier slot {i}")
        expected = expected_slot(m, actor, at, tick, serial, grants)
        check(g.slots[actor] == expected, f"{m.code} expected {expected}, got {g.slots[actor]}")
        if m.act == "Credit":
            bond = (m.qty, serial+1) if m.code in grants else None
            check(debt.get((actor, m.peer)) == bond, f"{m.code} wrong loan balance")
    return len(offers)


def menus(exe):
    field = [612, 1, 0, 2, 1, 5, 0, 13_000_000]
    n = sweep(exe, field, 2, 0, FIELD, {8_340_001: 0})
    # A stale application cannot resurrect a job on a closed field.
    closed = field + [1, 0, 0, 1, 1, 5, 2, 5_000_000]
    frames, _ = read(output(exe, closed), closed)
    one(frames[1], 0, act="Refused", detail=13_000_000)
    one(frames[1], 2, act="Refused", peer=2, at=0, item=0, qty=0, price=0, ref=0, detail=5_000_000)

    # Exactly the same menu, including 8020002, with two different answers.
    # Mask gift receipt 2 only for lender 2. Stranger 23 still lends one coin.
    landing = [27, 2, 0, 2, 1, 5, 1, 7_020_000, 1, 5, 2, 10_000_000]
    for mask in ([], [2, 1, 2, 2]):
        grants = {8_230_001: 0}
        if not mask:
            grants.update({8_020_001: 2, 8_020_002: 2, 8_020_003: 2})
        n += sweep(exe, landing + mask, 1, 8, LANDING, grants)

        # Try to pay on the next turn to check the game's own debt state.
        args = landing + mask + [2, 5, 1, 8_020_002, 3, 5, 1, 9_020_000]
        args[1] = 3
        frames, debt = read(output(exe, args), args)
        one(frames[1], 1, id=2, act="Gift", peer=2, item=2, qty=1)
        ask, reply = frames[2].slots[1]
        match(ask, dict(act="AskLoan", who=1, peer=2, qty=2))
        if mask:
            hidden, = frames[2].setup
            match(hidden, dict(act="Mask", who=2, peer=2, ref=2))
            match(reply, dict(act="LoanRefuse", who=2, peer=1, ref=ask.id))
            one(frames[3], 1, act="Refused", detail=9_020_000)
        else:
            match(reply, dict(act="Loan", who=1, peer=2, ref=2))
            one(frames[3], 1, act="Repay", peer=2, qty=2, price=2, ref=reply.id)
        check((1, 2) not in debt, "unexpected outstanding loan after the repayment attempt")
    return n


def test(exe):
    check(__debug__, "enable assertions for the replay audit")
    controls = SPEC["controls"]
    bases = {name: read(output(exe, args), args)[0] for name, args in controls.items()}
    check(len(SPEC["cases"]) == 25, "expected 25 acceptance cases")
    for c in SPEC["cases"]:
        name = c["control"]
        args = controls[name] + c["quad"]
        try:
            run, _ = read(output(exe, args), args)
            verify(c, bases[name], run)
        except (AssertionError, ValueError, TypeError, IndexError, KeyError) as err:
            raise ValueError(f"{c['id']}: {err}") from err
    n = menus(exe)
    print(f"25 forks, {n} menu entries, stale job and both repayment checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 turns.py ESTUARY")
    try:
        test(Path(sys.argv[1]).resolve())
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, IndexError, KeyError) as err:
        sys.exit(f"FAIL {err}")
