"""Replay committed writes, check the exchange rules and compare interventions."""
from collections import Counter
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "examples/delta.boy"
HOST = ROOT / "examples/delta_run.boy"
COIN, FIELD, OVEN, GRAIN, LOAF, CREDIT, MEALS, SHIFTS, SKILL, REGULAR = range(0, 400, 40)
OWES = REGULAR + 1600
PEOPLE = range(40)


def build(compiler, directory, tag="base"):
    text = RULES.read_text()
    if tag in ("Split", "Crew", "Tab"):
        text = "\n".join(line for line in text.splitlines() if not line.strip().startswith(tag + " when"))
    elif tag in ("1", "2"):
        text = text.replace("seek 3u", "seek " + tag + "u")
    else:
        assert tag == "base"
    program = Path(directory) / ("rules-" + tag + ".boy")
    exe = program.with_suffix("")
    program.write_text(text)
    subprocess.run([compiler, "release", exe, program, HOST], check=True)
    return exe


def replay(exe, seed=1, credit=1, closed=40, bakery=2, refresh=1, resume=None, *,
           radius=4, limit=180, union=False, panel=None, rotation=0):
    assert not union or radius == 4 and 1 <= union <= 96
    args = [seed, credit, closed, bakery, refresh]
    request = ""
    if resume:
        change, request = resume
        args.extend((change, "resume"))
    if panel is not None:
        assert not resume and closed == 40 and refresh == 1
        opening, edits = panel
        assert len(opening) == 40 and all(len(row) == 5 for row in opening)
        assert all(1 <= day <= 96 for day in edits)
        data = [credit, *(v for row in opening for v in row)]
        for day in range(1, 97):
            batch = edits.get(day, [])
            assert len({item[0] for item in batch}) == len(batch)
            assert all(i in PEOPLE and f in (0, 1) and o in (0, 1) for i, f, o in batch)
            data.extend([len(batch), *(v for row in batch for v in row)])
        assert all(type(v) is int and 0 <= v < 2**32 for v in data)
        args, request = ["panel"], "".join(f"{v}\n" for v in data)
    records = iter(subprocess.check_output([exe, *map(str, args)], input=request, text=True).splitlines())
    state = [0] * (OWES + 1600)
    for i in PEOPLE:
        if panel is not None:
            for col, v in zip((COIN, FIELD, OVEN, GRAIN, LOAF), opening[i]):
                state[col+i] = v
            continue
        seed = (seed * 1664525 + 1013904223) % 2**32
        state[i] = 1 + (seed >> 16) % 5
        if i % 5 == 0:
            state[FIELD+i] = state[GRAIN+i] = 1
        if i % 5 == bakery:
            state[OVEN+i], state[LOAF+i] = 1, 2
    state[CREDIT] = credit
    total = sum(state[:40])
    due, receivable = [0]*40, [0]*40

    def snapshot(actions, conflicts, trials=0, clipped=0, retries=0):
        rows = [[state[c+i] for c in (COIN, MEALS, GRAIN, LOAF, SKILL, SHIFTS)] +
                [due[i], receivable[i]] for i in PEOPLE]
        return dict(people=rows, actions=actions, conflicts=conflicts,
                    trials=trials, clipped=clipped, retries=retries)

    days = [snapshot([], 0)]
    for day in range(1, 97):
        if panel is not None:
            for i, f, o in edits.get(day, []):
                state[FIELD+i], state[OVEN+i] = f, o
        if closed < 40 and day in (25, 32):
            state[FIELD+closed] = int(day == 32)
        row = next(records).split()
        assert row[:2] == ["T", str(day)]
        n, conflicts, trials, clipped, retries = map(int, row[2:])
        assert n + conflicts <= 40 and retries <= 40 * refresh
        assert clipped <= 40 + retries and trials <= (40 + retries) * limit
        actions = []
        last = -1
        for _ in range(n):
            row = next(records).split()
            assert row[:2] == ["A", str(day)]
            i, step, j, goal, depth = int(row[2]), row[3], int(row[4]), row[5], int(row[6])
            place = (i - (day - 1) * rotation) % 40
            assert last < place and i in PEOPLE and j in PEOPLE and min(abs(i-j), 40-abs(i-j)) <= radius
            last = place
            assert (i == j) == (step in ("Home", "Learn", "Bake"))
            assert goal in ("Repay", "Home", "Buy", "Tab", "Learn", "Bake")
            assert 1 <= depth <= 3 and (depth == 1) == (step == goal)
            actions.append([i, step, j, goal, depth])
            delta = {}
            link = 40*i+j
            if step in ("Home", "Buy", "Tab"):
                assert 4 * state[MEALS+i] < day
                delta = {LOAF+j: -1, MEALS+i: 1}
                if step == "Buy":
                    delta.update({i: -1, j: 1, REGULAR+link: 1})
                if step == "Tab":
                    assert credit and state[REGULAR+link] and not state[OWES+link] and not state[i]
                    delta[OWES+link] = 1
            elif step == "Repay":
                delta = {i: -1, j: 1, OWES+link: -1}
            elif step == "Bake":
                assert state[OVEN+i] and state[LOAF+i] < 3
                delta = {GRAIN+i: -1, LOAF+i: 3}
            elif step == "Learn":
                assert not state[SKILL+i]
                delta = {SHIFTS+i: -2, SKILL+i: 1}
            elif step == "Order":
                assert state[OVEN+i]
                delta = {i: -2, j: 2, GRAIN+j: -1, GRAIN+i: 1}
                if union and day >= union:
                    delta[REGULAR+link] = 1
            elif step == "Deliver":
                assert union and day >= union and state[OVEN+j] and not state[GRAIN+j]
                delta = {j: -2, i: 2, GRAIN+i: -1, GRAIN+j: 1,
                         REGULAR+40*j+i: -1, SHIFTS+i: 1}
            else:
                assert step in ("Reap", "Crew", "Split")
                assert state[FIELD+j] and state[GRAIN+j] < 3
                delta = {SHIFTS+i: 1, GRAIN+j: 1}
                if step == "Split":
                    assert state[j] < 2
                    delta[GRAIN+i] = 1
                else:
                    delta.update({j: -2, i: 2})
                    if step == "Crew":
                        assert state[SKILL+i]
                        delta[GRAIN+j] = 2
            actual = dict(zip(map(int, row[7::2]), map(int, row[8::2])))
            expected = {cell: state[cell]+value for cell, value in delta.items()}
            assert len(row) == 7+2*len(delta) and actual == expected, (args, day, row, expected)
            for cell, value in actual.items():
                assert 0 <= value < 2**32
                state[cell] = value
            if OWES+link in delta:
                due[i] += delta[OWES+link]
                receivable[j] += delta[OWES+link]
        assert sum(state[:40]) == total and sum(due) == sum(receivable)
        days.append(snapshot(actions, conflicts, trials, clipped, retries))
    for i in PEOPLE:
        assert next(records) == f"F {i} {state[i]} {state[MEALS+i]} {state[GRAIN+i]} {state[LOAF+i]}"
    assert next(records, None) is None
    return days


def measures(days):
    events = [a for day in days for a in day["actions"]]
    meals = [p[1] for p in days[-1]["people"]]
    return [sum(meals), min(meals), len(events), sum(d["trials"] for d in days),
            sum(d["clipped"] for d in days), sum(d["conflicts"] for d in days),
            sum(a[1] == "Tab" for a in events), sum(a[1] == "Repay" for a in events)]


def late(days, closed):
    return Counter((i, step, j) for day in days[73:] for i, step, j, _, _ in day["actions"]
                   if step in ("Buy", "Order", "Crew", "Reap", "Split", "Tab", "Repay")
                   and all(4 < abs(x - closed) < 36 for x in (i, j)))


def reform(compiler, directory, old, step, day, seed=1):
    """Build a new rule body. Require the same journal and pending state before day."""
    assert step in ("Tab", "Crew", "Split") and 1 <= day <= 96
    marker = step + " when "
    text = RULES.read_text()
    assert text.count(marker) == 1
    rule = marker + f"tick < {day}u && "
    changed = Path(directory) / "changed.boy"
    changed.write_text(text.replace(marker, rule))
    new = changed.with_suffix("")
    subprocess.run([compiler, "release", new, changed, HOST], check=True)
    prefix = subprocess.check_output([old, str(seed), "1", "40", "2", "1", str(day), "pause"], text=True)
    receipt = prefix.splitlines()[-1] + "\n"
    after = replay(new, seed, resume=(day, receipt))
    assert not any(a[1] == step for d in after[day:] for a in d["actions"])
    return after, receipt


def experiment(compiler, directory, full):
    variants = {v: build(compiler, directory, v) for v in ("base", "Split", "Crew", "1", "2")}
    if not full:
        before = replay(variants["base"])
        after, receipt = reform(compiler, directory, variants["base"], "Tab", 33)
        assert before[:33] == after[:33]
        assert before[-1]["people"] != after[-1]["people"]
        assert any(a[1] == "Repay" for d in after[33:] for a in d["actions"])
        # Removing the service from day one destroys existing claims.
        retroactive = build(compiler, directory, "Tab")
        bad = subprocess.run([retroactive, "1", "1", "40", "2", "1", "33", "resume"],
                             input=receipt, capture_output=True, text=True)
        assert bad.returncode != 0 and "divergent replay" in bad.stderr + bad.stdout
        print("ok  prospective closure, retained claims and rejected retrospective edit")
        seeds = [1]
    else:
        seeds = list(range(7001, 7025))
    for shifted in range(2 if full else 1):
        results = {}
        nonlocal_changes = 0
        for ix, seed in enumerate(seeds):
            oven = (1, 3, 4)[ix % 3] if shifted else 2
            field = seed % 8 * 5
            for tag in [*variants, "snapshot", "cash", "closure"]:
                days = replay(variants.get(tag, variants["base"]), seed, int(tag != "cash"),
                              field if tag == "closure" else 40, oven, int(tag != "snapshot"))
                results.setdefault(tag, []).append(measures(days))
                if tag == "base":
                    base = days
                if tag == "closure":
                    assert days[:25] == base[:25]
                    nonlocal_changes += late(days, field) != late(base, field)
        print("shifted", shifted, "runs", len(seeds), "late distant trade changes", nonlocal_changes)
        print("variant meals sum_minima actions extensions clips conflicts tabs repayments base_wins ties losses median_delta")
        for tag, totals in results.items():
            diff = [a[0]-b[0] for a, b in zip(results["base"], totals)]
            label = {"1": "depth1", "2": "depth2", "Crew": "noCrew", "Split": "noSplit"}.get(tag, tag)
            print(label, *(sum(v) for v in zip(*totals)), sum(x > 0 for x in diff), diff.count(0),
                  sum(x < 0 for x in diff), statistics.median(diff), flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    with tempfile.TemporaryDirectory() as directory:
        experiment(sys.argv[1], directory, "--full" in sys.argv)
