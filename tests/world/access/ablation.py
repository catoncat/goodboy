"""Run python3 -B tests/world/access/ablation.py [build/goodboy] from the root.

Block selected distance-five trades without changing the ten candidate slots.
The ovens cut combines grain and bread. The all cut also blocks field jobs.
The once and from33 branches test a single resale and a late ovens cut.
Incoming counts orders sourced outside the ovens. The final three columns
give paired meal totals for the day-one cuts. Other columns describe seed 1.
Failure to recover bakes under the ovens cut on unclipped runs would count
against the proposed explanation.
"""
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
RULES = (ROOT / "examples/delta.boy").read_text()
HOST = ROOT / "examples/delta_run.boy"
GRAIN, BREAD, JOBS = ("Order",), ("Buy", "Tab"), ("Reap", "Crew", "Split")
OVENS = GRAIN + BREAD
CUTS = {"none": (), "grain": GRAIN, "bread": BREAD, "ovens": OVENS,
        "jobs": JOBS, "all": OVENS + JOBS, "once": GRAIN, "from33": OVENS}


def rules(radius, limit, cut):
    src = RULES.replace("near 4u", f"near {radius}u").replace("limit 180u", f"limit {limit}u")
    # For distinct neighbors at radius <= 5 on this 40-row ring, matching
    # residues mean distance five. This adds no field reads or cost changes.
    guard = "self % 5u != target % 5u"
    if cut == "once":
        guard = "tick != 2u || self != 7u || target != 2u"
    if cut == "from33":
        guard = "tick < 33u || " + guard
    for step in CUTS[cut]:
        marker = step + " when "
        assert src.count(marker) == 1
        src = src.replace(marker, marker + "(" + guard + ") && ")
    return src  # Existing debts remain repayable.


def observe(log, radius, cut):
    rows = iter(log.splitlines())
    steps, orders, actions = Counter(), {}, {}
    clips = diverted = peer = food = jobs = splits = 0
    for day in range(1, 97):
        turn = next(rows).split()
        assert turn[:2] == ["T", str(day)]
        clips += int(turn[5])
        last = -1
        for _ in range(int(turn[2])):
            row = next(rows).split()
            assert row[:2] == ["A", str(day)]
            i, step, j, goal = int(row[2]), row[3], int(row[4]), row[5]
            distance = min(abs(i-j), 40-abs(i-j))
            assert last < i < 40 and 0 <= j < 40 and distance <= radius
            last = i
            actions[day, i] = (step, j)
            steps[step] += 1
            splits += step == "Split" and i % 5 == 2
            if step == "Order" and goal == "Bake":
                orders[i] = day
            if distance == 5:
                if cut != "once" and (cut != "from33" or day >= 33):
                    assert step not in CUTS[cut]
                jobs += step in JOBS
                food += step in BREAD
                if step == "Order":
                    peer += 1
                    # The seller ordered to bake, then sold its last grain
                    # before its next commit slot (same day or next morning).
                    previous_slot = day if j < i else day - 1
                    if orders.get(j) == previous_slot:
                        writes = dict(zip(map(int, row[7::2]), map(int, row[8::2])))
                        assert writes[120+j] == 0
                        diverted += 1
    meals = grain = loaves = 0
    for i in range(40):
        row = next(rows).split()
        assert row[:2] == ["F", str(i)]
        meals += int(row[3])
        grain += int(row[4]) if i % 5 == 2 else 0
        loaves += int(row[5])
    assert next(rows, None) is None
    incoming = steps["Order"] - peer
    assert incoming + splits == steps["Bake"] + grain
    assert 16 + 3 * steps["Bake"] == meals + loaves
    assert meals == steps["Home"] + steps["Buy"] + steps["Tab"]
    return (meals, steps["Bake"], loaves, incoming, peer, diverted, food, jobs, clips), actions


def experiment(compiler, tmp):
    src, exe = tmp / "rules.boy", tmp / "town"
    print("limit near blocked meals bakes loaves incoming peer_orders diverted",
          "peer_meals jobs5 clips seed2 seed3 seed4")
    for limit, expected in [(180, (802, 469)), (1800, (804, 520))]:
        receipts = {}
        for radius, cut in [(4, "none")] + [(5, key) for key in CUTS]:
            src.write_text(rules(radius, limit, cut))
            subprocess.run([compiler, "release", exe, src, HOST], check=True)
            args = [exe, "1", "1", "40", "2", "1"]
            start = {"once": 2, "from33": 33}.get(cut)
            if start:
                args.extend([str(start), "resume"])
            log = subprocess.check_output(args, text=True, input=receipts.get(start))
            result, actions = observe(log, radius, cut)
            if limit == 1800:
                assert result[-1] == 0
            if cut == "none":
                assert result[0] == expected[radius-4]
                if radius == 5:
                    wide = actions
                    for day in (2, 33):
                        prefix = subprocess.check_output([*args, str(day), "pause"], text=True)
                        receipts[day] = prefix.splitlines()[-1] + "\n"
            if start:
                first = min(k for k in wide.keys() | actions.keys() if wide.get(k) != actions.get(k))
                assert first == (start, 7 if cut == "once" else 12)
            if cut == "once":
                assert wide[2, 2] == ("Order", 5) and wide[2, 7] == ("Order", 2)
                assert actions[2, 7] in (("Order", 5), ("Order", 10))
                assert wide[3, 2] == ("Order", 7)
                for i in (2, 7):
                    assert wide[3, i][0] == "Order" and wide[4, i] == actions[3, i] == ("Bake", i)
            if cut == "from33":
                if limit == 1800:
                    assert wide[33, 12] == ("Buy", 17) and actions[33, 12] == ("Bake", 12)
                else:
                    assert wide[33, 12] == ("Order", 7) and actions[33, 12] == ("Order", 10)
            others = []
            if not start:
                for seed in ("2", "3", "4"):
                    paired = subprocess.check_output([exe, seed, *args[2:]], text=True)
                    metrics, _ = observe(paired, radius, cut)
                    if limit == 1800:
                        assert metrics[-1] == 0
                    others.append(metrics[0])
            print(limit, radius, cut, *result, *others, flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    with tempfile.TemporaryDirectory() as directory:
        experiment(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/goodboy", Path(directory))
