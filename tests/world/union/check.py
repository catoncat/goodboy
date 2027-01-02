"""Paired controls for paid repeat orders. Run with Python assertions enabled."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import delta

UNION = delta.ROOT / "examples/delta_union.boy"
OWNERS = range(0, 40, 5)


def builds(compiler, directory, limit):
    base = delta.RULES.read_text()
    both = UNION.read_text()
    delivery, = (s for s in both.splitlines(keepends=True) if s.strip().startswith("Deliver "))
    issue = both.replace(delivery, "")
    idle = both.replace("target.coin + grain + regular;", "target.coin + grain;")
    assert idle.replace(delivery, "") == base and issue != base
    for name, source in (("base", base), ("issue", issue), ("idle", idle), ("both", both)):
        exe = Path(directory) / f"{name}-{limit}"
        path = exe.with_suffix(".boy")
        path.write_text(source.replace("limit 180u", f"limit {limit}u"))
        subprocess.run([compiler, "release", exe, path, delta.HOST], check=True)
        if name == "both":
            probe = Path(directory) / f"terms-{limit}"
            terms = Path(__file__).with_name("terms.boy")
            subprocess.run([compiler, "release", probe, path, terms], check=True)
            plan = subprocess.check_output([probe], text=True).strip()
            assert plan == {180: "clipped", 4096: "Deliver Deliver Learn"}[limit]
            print("ok  repeat terms and supplier choice, two orders at", limit, plan)
        yield name, exe


def audit(days, bakery, grants):
    """Keep bread purchases and repeat rights in separate books, in commit order."""
    ovens = range(bakery, 40, 5)
    tickets, trips, grain = Counter(), Counter(), Counter()
    bought = set()
    delivered = set()
    baked = 0
    for day in days:
        for i, step, j, goal, _ in day["actions"]:
            if step == "Order":
                assert i in ovens and j not in ovens
                tickets[i, j] += int(grants)
            elif step == "Deliver":
                assert tickets[j, i] > 0 and grain[j] == 0
                assert goal in ("Buy", "Repay", "Learn")
                tickets[j, i] -= 1
                trips[i] += 1
                grain[j] += 1
                delivered.add(j)
            elif step == "Buy":
                assert j in ovens and i not in ovens
                bought.add((i, j))
            elif step == "Tab":
                assert (i, j) in bought
            elif step == "Learn" and i in OWNERS:
                assert trips[i] >= 2
            # Count only bakes with no other grain source since the delivery.
            if step in ("Order", "Split") and i in ovens:
                grain[i] += 1
                delivered.discard(i)
            elif step == "Bake":
                grain[i] -= 1
                baked += i in delivered
                delivered.discard(i)
        assert all(grain[i] == day["people"][i][2] for i in ovens)
        for i in OWNERS:
            skill, shifts = day["people"][i][4:6]
            assert trips[i] == shifts + 2 * skill
    assert bought.isdisjoint(tickets)
    return sum(trips.values()), baked


def witness(days):
    # Both ovens bake. The supplier earns two shifts while trying to buy food.
    for day, i, step, j, goal in (
        (1, 17, "Order", 15, "Bake"), (5, 12, "Order", 15, "Bake"),
        (9, 15, "Deliver", 12, "Buy"), (10, 12, "Bake", 12, "Bake"),
        (10, 15, "Deliver", 17, "Buy"), (10, 17, "Bake", 17, "Bake"),
        (11, 15, "Learn", 15, "Learn"),
    ):
        assert any(a[:4] == [i, step, j, goal] for a in days[day]["actions"])
    assert [days[d]["people"][15][4:6] for d in (9, 10, 11)] == [[0, 1], [0, 2], [1, 0]]


def compare(programs, cases, limit):
    totals = {name: [] for name in programs}
    print("limit", limit, "cases", cases)
    for seed, bakery in cases:
        for name, exe in programs.items():
            grants = name in ("issue", "both")
            days = delta.replay(exe, seed, bakery=bakery, limit=limit, union=grants)
            if name == "base":
                base = days
            if name == "issue":
                assert days == base  # snapshots omit regular, checked separately by replay
            people = days[-1]["people"]
            owners = sum(people[i][4] for i in OWNERS)
            others = sum(p[4] for p in people) - owners
            meals, floor, _, trials, clips, *_ = delta.measures(days)
            trips, baked = audit(days, bakery, grants)
            if name != "both":
                assert trips == owners == 0
            elif (seed, bakery, limit) == (1, 2, 180):
                witness(days)
                assert owners == 8
            elif (seed, bakery, limit) == (9101, 1, 180):
                start = days[34]["people"]
                assert start[25][1:6] == [9, 2, 0, 0, 0]
                for j in (21, 26):
                    assert start[j][0] >= 2 and start[j][2] == 0
                    assert any(a[:3] == [j, "Order", 25] for d in days[:35] for a in d["actions"])
                assert people[25][4:6] == [0, 0]
            if limit == 4096:
                assert clips == 0
                if name == "idle":
                    assert all(a["actions"] == b["actions"] for a, b in zip(days, base))
            totals[name].append((owners, others, trips, meals, floor, clips, trials, baked))
    print("rules owners others deliveries meals sum_minima clips trials direct_bakes")
    for name, rows in totals.items():
        print(name, *map(sum, zip(*rows)))
    for name in ("base", "idle"):
        diff = [a[3] - b[3] for a, b in zip(totals["both"], totals[name])]
        print("meal changes vs", name, *diff)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--full"]):
        sys.exit("usage: python3 -B tests/world/union/check.py build/goodboy [--full]")
    with tempfile.TemporaryDirectory() as tmp:
        runs = dict(builds(sys.argv[1], tmp, 180))
        compare(runs, [(1, 2)], 180)
        if "--full" in sys.argv:
            compare(runs, [(9101 + i, 1 + i % 4) for i in range(8)], 180)
            compare(dict(builds(sys.argv[1], tmp, 4096)), [(1, 2)], 4096)
