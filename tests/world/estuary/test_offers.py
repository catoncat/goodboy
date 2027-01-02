#!/usr/bin/env python3
"""Run with python3 -B test_offers.py TOWN. All replies come from real menus."""
from pathlib import Path
import subprocess
import sys

town = Path(sys.argv[1]).resolve(strict=True)


def play(ticks, *edits, seed=51512):
    args = [seed, ticks, 2048, 2]
    for edit in sorted(edits, key=lambda e: e[0]):
        args.extend(edit)
    out = subprocess.check_output([town, *map(str, args)], text=True)
    return [tuple(int(v) if v.isdigit() else v for v in line.split())
            for line in out.splitlines()]


def menu(rows, act):
    row, = [r for r in rows if r[0] == "M" and r[2] == act]
    assert len(row) == 10 and 0 < row[1] < 2**32 and 0 < row[9] < 2**32, row
    return row


def reply(t, actor, row):
    return (t, 5, actor, row[1]), (t, 7, actor, row[9])


def event(rows, t, act, actor):
    row, = [r for r in rows if r[0] == "E" and r[2:5] == (t, act, actor)]
    return row


def refused(rows, t, actor, row):
    assert event(rows, t, "Refused", actor)[5:] == (actor, 4, 0, 0, 0, 0, row[1])


def held(rows):
    return [r[-2:] for r in rows if r[0] == "T"]


def purse(rows, actor):
    return [(r[6], r[8]) for r in rows if r[:2] == ("P", actor)]


def wait(t, actor=2):
    return t, 5, actor, 10000000


one = (1, 5, 2, 30010001)
two = (1, 5, 2, 30010002)
pause = [wait(t) for t in range(3, 6)]
listed = play(7, two, (2, 6, 1, 0), (3, 6, 1, 0), *pause, (6, 6, 2, 0),
              wait(6), (7, 6, 2, 0))
agree, drop, collect, dispute = [menu(listed, name) for name in
                                 ("Agree", "Drop", "Collect", "Dispute")]
assert agree[3:9] == (2, 2, 1, 2, 3, 4)
assert collect[3:9] == dispute[3:9] == (1, 2, 1, 2, 122, 4)
assert collect[1] != dispute[1]

# A three-tick-old meal is good. The seller earns two and the buyer gets one.
paid = play(6, two, *reply(2, 1, agree), *reply(3, 1, drop), *pause, *reply(6, 2, collect))
assert event(paid, 2, "Agree", 1)[9:] == (2, 3, 4)
assert event(paid, 3, "Drop", 1)[9:] == (2, 42, 4)
assert event(paid, 6, "Collect", 2)[9:] == (2, 122, 4)
assert held(paid) == [(0, 0), (2, 0), (2, 0), (2, 1), (2, 1), (2, 1), (0, 0)]
assert purse(paid, 1)[6][0] == purse(listed, 1)[6][0] + 2
assert purse(paid, 2)[6] == (4, 2)

# Only the price changes. The cheaper agreement works with fresh consent.
cheap = play(2, one, (2, 6, 1, 0), *reply(2, 1, agree))
refused(cheap, 2, 1, agree)
assert held(cheap)[-1] == (1, 0)
fresh = menu(cheap, "Agree")
assert fresh[6:9] == (1, 3, 4)
low = play(3, one, *reply(2, 1, fresh), *reply(3, 1, drop))
assert event(low, 2, "Agree", 1)[9:] == (1, 3, 4)
refused(low, 3, 1, drop)
assert held(low)[-1] == (1, 0)

# Same final price, opening ID, drop ID and dates, but a different price path.
raised = reply(2, 1, menu(cheap, "Counter"))
counter = play(6, one, *raised, (3, 6, 2, 0), (3, 6, 1, 0), wait(4), wait(5),
               (6, 6, 2, 0), *reply(6, 2, collect))
assert event(counter, 2, "Counter", 1)[9:] == (2, 3, 4)
assert menu(counter, "Collect")[3:9] == collect[3:9]
refused(counter, 6, 2, collect)
assert held(counter)[2:4] == [(1, 0), (2, 1)]
accepted = play(6, one, *raised, *reply(3, 2, menu(counter, "Agree")),
                *reply(3, 1, menu(counter, "Drop")), wait(4), wait(5),
                *reply(6, 2, menu(counter, "Collect")))
assert event(accepted, 3, "Agree", 2)[9:] == (2, 42, 4)
assert event(accepted, 3, "Drop", 1)[9:] == (2, 82, 4)
assert event(accepted, 6, "Collect", 2)[9:] == (2, 122, 4)
assert held(accepted)[-1] == (0, 0) and purse(accepted, 2)[-1] == (4, 2)
passed = play(3, one, *raised, *reply(3, 2, menu(counter, "PassOrder")))
assert event(passed, 3, "PassOrder", 2)[9:] == (1, 42, 4)
assert held(passed)[-1] == (0, 0) and purse(passed, 2)[-1][0] == 6

# A stale pickup must be disputed explicitly. Refusal leaves custody intact
# through the due tick. An automatic refund references the drop exactly once.
late = play(7, two, *pause, wait(6), *reply(7, 2, dispute))
assert event(late, 7, "Dispute", 2)[9:] == (2, 122, 4)
assert held(late)[-1] == (0, 0) and purse(late, 2)[7] == (6, 1)
assert purse(late, 1)[7] == purse(listed, 1)[7]
expired = play(12, two, *pause, wait(6), *reply(7, 2, collect),
               *(wait(t) for t in range(8, 13)))
refused(expired, 7, 2, collect)
assert held(expired)[7:12] == [(2, 1)] * 5
assert event(expired, 12, "Refund", 40)[5:] == (2, 4, 2, 1, 2, 122, 1)
assert held(expired)[-1] == (0, 0) and purse(expired, 2)[12] == (6, 1)

# A Mask after opening leaves the saved agreement valid but shifts its ID.
# Move it before opening to change the root alone while keeping Agree 43.
same = play(3, two, (2, 1, 39, 0), *reply(2, 1, agree), (3, 6, 1, 0), *reply(3, 1, drop))
assert event(same, 2, "Agree", 1) == ("E", 43, 2, "Agree", 1, 2, 4, 2, 1, 2, 3, 4)
refused(same, 3, 1, drop)
moved = play(3, (1, 1, 39, 0), two, *reply(3, 1, menu(same, "Drop")))
assert event(moved, 2, "Agree", 1) == ("E", 43, 2, "Agree", 1, 2, 4, 2, 1, 2, 4, 4)
refused(moved, 3, 1, menu(same, "Drop"))
missing = play(5, two, (2, 5, 1, agree[1]), *reply(3, 1, agree), wait(4, 1))
refused(missing, 2, 1, agree)
refused(missing, 3, 1, agree)
assert event(missing, 5, "Refund", 40)[5:] == (2, 4, 2, 0, 2, 3, 1)

# Hold the cook off until expiry, then leave both parties free to retry.
delays = [wait(t, 25) for t in (18, 19, 20)] + [wait(18, 31), wait(21, 31),
                                               wait(21, 24), wait(22, 24)]
blocked = play(22, *delays, (22, 1, 31, 687), seed=37)
refund = event(blocked, 21, "Refund", 40)
assert refund[5:] == (31, 4, 2, 0, 1, 687, 25)
assert event(blocked, 22, "Talk", 31)[5] == 1
retry = play(22, *delays, (22, 1, 31, refund[1]), seed=37)
assert event(retry, 22, "Order", 31)[5] == 25
print("Passed 14 short replays covering consent, custody, expiry and cooldown.")
