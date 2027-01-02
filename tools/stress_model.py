"""Offline sensitivity checks. Run python3 -B tools/stress_model.py from any directory."""
from copy import deepcopy
from itertools import combinations
import json
import math
from pathlib import Path
from statistics import median

from ladder import ladder, roster
from project import MIB, aggregate, costs, project

ROOT = Path(__file__).resolve().parents[1] / "evidence"
R, T = "racce-native", "tas-tas"


def load(name):
    return json.loads((ROOT / name).read_text())


def paired(data, groups, ref, raw_rss=1):
    """Apply TAS-relative calibration to each time or memory part separately."""
    r = aggregate(data, groups, R, memory_scale=raw_rss)
    r[2][1] *= raw_rss
    t = aggregate(data, groups, T)
    return [r[0]] + [[max(1 if i == 4 else 0, p * a / b)
                      for p, a, b in zip(ref[i], r[i], t[i], strict=True)]
                     for i in range(1, 5)]


def neutralize(data, names, keep_losses):
    """Replace job times inside matched rounds, before geometric means and medians."""
    trial = deepcopy(data)
    peer = {r["round"]: r["jobs"] for r in data["runs"] if r["fighter"] == T}
    for r in trial["runs"]:
        if r["fighter"] == R:
            for job in names:
                entry = r["jobs"][job]
                target = peer[r["round"]][job][0]
                entry[0] = max(entry[0], target) if keep_losses else target
    return trial


def stress(row, dev=1, start=1, peak=1, rss=1, ship=1, kit=1):
    # RSS here means the two already-scored memory readings. Scaling raw
    # resident bytes prior to the per-job floor would be a different scenario.
    expr, loop, boot, speed, mem, disk = row
    return [expr, loop * dev, boot * math.sqrt(start * rss), speed * peak,
            mem * rss, disk * math.sqrt(ship * kit)]


def main():
    snapshot, run = load("field.json"), load("optimized.json")
    field = roster(snapshot)
    ranked, _ = ladder(field)
    published = [(x["id"], x["skin"], x["score"]) for x in snapshot["ladder"]]
    if [(lang, skin, round(score, 1)) for lang, (_, score, skin) in ranked.items()] != published:
        raise ValueError("field score mismatch")
    if run["absent"] or any("error" in r for r in run["runs"]):
        raise ValueError("incomplete local match")
    ref = next(s["parts"] for f in snapshot["fighters"] for s in f["skins"] if s["id"] == T)
    groups = list(snapshot["groups"].values())
    jobs = sum(groups, [])
    sizes = dict((k, int(v)) for k, v in map(str.split, (ROOT / "disk-optimized.txt").read_text().splitlines()))
    disk = [value + (sizes["racce-" + k] - sizes["tas-" + k]) / MIB
            for value, k in zip(ref[5], ["app", "dev"], strict=True)]
    parts = paired(run, groups, ref) + [disk]
    base = costs(parts)
    draw = snapshot["draw"]

    def scores(row):
        ranks, duel = project(field, row)
        rank, score, _ = ranks["racce"]
        rival = max(value[1] for name, value in ranks.items() if name != "racce")
        return rank, score, ranks["tas"][1], duel, score - rival

    def report(label, row):
        rank, score, tas, duel, gap = scores(row)
        print(f"{label:<34} {rank:>2}  {score:6.3f}  {tas:6.3f}  {gap:+6.3f}  {duel:6.3f}  {row[3]:5.3f}")

    def threshold(row, factors, kind):
        def passed(factor):
            _, _, _, duel, gap = scores(stress(row, **{name: factor for name in factors}))
            return (gap > 0, duel >= 50 + draw, duel >= 50 - draw)[kind]
        lo, hi = 1., 2.
        if not passed(lo):
            return lo
        while passed(hi):
            hi *= 2
            if hi > 65536:
                return math.inf
        for _ in range(15):
            mid = (lo + hi) / 2
            if passed(mid):
                lo = mid
            else:
                hi = mid
        return hi

    print(f"Offline stress test | {snapshot['measured']['date']} | {len(field)} published scores verified")
    print(f"{run['rounds']} local rounds. Reweight all languages after inserting Racce. No probabilities.")
    print("Racce modeled parts", [[round(x, 4) for x in axis] for axis in parts])
    print("Gap is Racce minus its best rival. Duel draw within 0.5 of 50. Peak in ms.")
    print(f"{'Scenario':<34}  #   Racce     TAS    Gap    Duel   Peak")
    report("Relative transfer", base)
    for i in range(run["rounds"]):
        single = dict(run, rounds=1, runs=[dict(r, round=0) for r in run["runs"] if r["round"] == i])
        report(f"Only local pair {i+1}", costs(paired(single, groups, ref) + [disk]))

    def raw_time(job, skin):
        return median(r["jobs"][job][0] for r in run["runs"] if r["fighter"] == skin)

    order = sorted(jobs, key=lambda j: raw_time(j, T) / raw_time(j, R), reverse=True)
    for count in [1, 3, 5]:
        trial = neutralize(run, order[:count], False)
        report(f"Tie top {count} with TAS", costs(paired(trial, groups, ref) + [disk]))
    erased = costs(paired(neutralize(run, jobs, True), groups, ref) + [disk])
    parity = costs(paired(neutralize(run, jobs, False), groups, ref) + [disk])
    if parity[3] != field["tas"][T][3]:
        raise ValueError("all-job parity must reproduce the TAS peak")
    report("Lose all gains, keep losses", erased)
    report("All 20 jobs tie TAS", parity)
    report("TAS peak, dev & startup +25%", stress(parity, dev=1.25, start=1.25))
    report("TAS peak, dev & startup +30%", stress(parity, dev=1.3, start=1.3))
    previous = load("arm-fight.json")
    if (previous["rules"] != run["rules"] or previous["answers"] != run["answers"]
            or previous["fighters"][T]["pins"] != run["fighters"][T]["pins"]):
        raise ValueError("previous run uses incompatible inputs or TAS build")
    report("Restore older 20 job ratios", costs(parts[:3] + [paired(previous, groups, ref)[3]] + parts[4:]))
    for label, kw in [
        ("Dev x2", dict(dev=2)), ("Startup time x2", dict(start=2)),
        ("Dev & startup time x2", dict(dev=2, start=2)),
        ("Toolchain x2", dict(kit=2)), ("Toolchain x5", dict(kit=5)),
        ("Ship & toolchain x2", dict(ship=2, kit=2)),
        ("All times +50%, RSS +10%", dict(dev=1.5, start=1.5, peak=1.5, rss=1.1)),
        ("Above + toolchain x2", dict(dev=1.5, start=1.5, peak=1.5, rss=1.1, kit=2)),
    ]:
        report(label, stress(base, **kw))
    proportional = [p * sizes["racce-" + k] / sizes["tas-" + k]
                    for p, k in zip(ref[5], ["app", "dev"], strict=True)]
    report("Multiplicative disk transfer", costs(parts[:5] + [proportional]))
    for factor in [1.5, 2]:
        recalibrated = costs(paired(run, groups, ref, raw_rss=factor) + [disk])
        report(f"Raw RSS x{factor:g} before floor", recalibrated)
        report(f"Raw RSS x{factor:g}, Peak +50%", stress(recalibrated, peak=1.5))
    print("Largest local job ratios:", ", ".join(f"{j} {raw_time(j,T)/raw_time(j,R):.2f}x" for j in order[:5]))
    print("Tie means equal time in each paired round, preserving all 20 job slots and original memory.")
    print("RSS stress scales startup memory and scored extra memory after the 1 MiB floor.")
    print("Raw RSS instead scales local startup bytes and each job's additional bytes before the floor.")
    print("Reversal factors, holding everything else fixed. Relative to the modeled Racce costs.")
    print(f"{'Equal multiplier on':<28} {'lose #1':>9} {'duel draw':>11} {'duel loss':>11}")
    axes = ("dev", "start", "peak", "rss", "ship", "kit")
    for factors in [(a,) for a in axes] + [axes[:2], axes[2:4], axes[:3], axes[:4], axes]:
        cells = [threshold(base, factors, i) for i in range(3)]
        values = [f"{x:.4f}" if math.isfinite(x) else ">65536" for x in cells]
        print(f"{'+'.join(factors):<28} {values[0]:>9} {values[1]:>11} {values[2]:>11}")
    print("Smallest number of levers at a common penalty; ties resolved by worst ladder gap.")
    for penalty in [1.25, 1.5, 2]:
        for k in range(1, len(axes) + 1):
            options = [("+".join(combo), stress(base, **dict.fromkeys(combo, penalty)))
                       for combo in combinations(axes, k)]
            label, row = min(options, key=lambda x: scores(x[1])[-1])
            if scores(row)[-1] <= 0 or k == len(axes):
                report(f"{penalty:g}x {label}", row)
                break
    print("Finite scenarios only. Local hardware ratios, absolute disk deltas and future rival costs may drift.")


if __name__ == "__main__":
    main()
