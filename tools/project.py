#!/usr/bin/env python3
"""Project a local CompilerBench fight or a hypothetical Racce onto a published field.

  python3 tools/project.py --html board.html
  python3 tools/project.py data.json --html board.html --disk 0.3 2 --peak-scale 1.2

Without a fight JSON, use a 100 ms development session, expression parts
6209/2.68/530, and TAS's other metrics. All overrides are hypotheses.
"""

import argparse
import json
import math
from pathlib import Path
from statistics import fmean, geometric_mean, median

if __package__:
    from .ladder import ladder, ratio, read_snapshot, roster
else:
    from ladder import ladder, ratio, read_snapshot, roster

MIB = 1 << 20


def aggregate(data, groups, skin, memory_scale=1):
    """Match engine/roster.py rounds() and results(), including both rounding steps."""
    code = data["code"][skin.split("-", 1)[0]]
    disk = data["fighters"][skin]["disk"]
    runs = [r for r in data["runs"] if r["fighter"] == skin]
    if not runs or any("error" in r for r in runs):
        raise ValueError(f"{skin} has missing or failed rounds")
    if sorted(r["round"] for r in runs) != list(range(data["rounds"])):
        raise ValueError(f"{skin} needs exactly one reading for every round")
    size = [code["tokens"], code["stripped"] / code["gzip"], sum(code["changes"].values())]
    storage = [(disk[0] + disk[1]) / MIB, disk[2] / MIB] if disk else []
    rows = []
    for run in runs:
        start, held = (median(s[i] for s in run["startup"]) for i in (0, 1))
        jobs = run["jobs"]
        if len(run["loop"]) != 11:
            raise ValueError("expected one cold and ten warm loops")
        speed = [geometric_mean(jobs[j][0] / 1e6 for j in g) for g in groups]
        # The 1 MiB floor applies separately to each job, before aggregation.
        memory = [geometric_mean(max(1, (jobs[j][1] - held) * memory_scale / MIB)
                                 for j in g) for g in groups]
        rows.append((size, [sum(run["loop"]) / 1e6], [start / 1e6, held / MIB],
                     speed, memory, storage))
    return [[round(median(col), 3) for col in zip(*axis)] for axis in zip(*rows)]


def costs(parts):
    if not all(parts) or not all(0 < x < math.inf for axis in parts for x in axis):
        raise ValueError("all six axes need finite, positive readings")
    return [math.exp(round(fmean(math.log(x) for x in axis), 6)) for axis in parts]


def project(field, row):
    ranked, fight = ladder({**field, "racce": {"racce": row}})
    tas = field["tas"][ranked["tas"][2]]
    return ranked, fight(row, tas)


def limits(field, row, draw):
    """Find the peak time at which each win disappears. Reweight the entire field each time."""
    def wins(ms, duel):
        ranked, score = project(field, [*row[:3], ms, *row[4:]])
        if duel:
            return score >= 50 + draw
        return ranked["racce"][1] > max(s for k, (_, s, _) in ranked.items() if k != "racce")

    for duel in (False, True):
        low, high = 0.0001, 1.0
        if not wins(low, duel):
            yield None
            continue
        while wins(high, duel):
            high *= 2
        for _ in range(18):
            mid = (low + high) / 2
            if wins(mid, duel):
                low = mid
            else:
                high = mid
        yield low


def run(args):
    data = read_snapshot(args.html)
    field = roster(data)
    base, _ = ladder(field)
    if [(lang, skin, round(score, 1)) for lang, (_, score, skin) in base.items()] != [
            (x["id"], x["skin"], x["score"]) for x in data["ladder"]]:
        raise ValueError("published ladder no longer matches the scoring model")
    tas_id = base["tas"][2]
    tas = field["tas"][tas_id]
    official = data["measured"]
    print("Scenario estimate only. Time and memory measurements from different machines cannot establish a ranking.")
    print(f"Published snapshot {official['date']}  {official['cpu']}  {len(field)} languages  "
          f"TAS #{base['tas'][0]} {base['tas'][1]:.3f}  Peak {tas[3]:.3f} ms")
    if args.fight:
        local = json.loads(Path(args.fight).read_text(encoding="utf-8"))
        parts = aggregate(local, list(data["groups"].values()), args.skin, args.memory_scale)
        print(f"Local run {args.skin}  {local['machine'].get('cpu', '?')}  {local['rounds']} rounds")
        if not parts[5] and not args.disk:
            raise ValueError("no Docker disk measurements, supply --disk SHIP_MIB DEV_MIB")
    else:
        parts = next(s["parts"] for f in data["fighters"] for s in f["skins"] if s["id"] == tas_id)
        parts = [[6209, 2.68, 530], [100], *parts[2:]]
        parts[4] = [max(1, m * args.memory_scale) for m in parts[4]]
        print("The scenario uses TAS measurements as defaults except for expressiveness and development time.")
    if args.disk:
        parts[5] = args.disk
        print("Disk costs use the supplied estimates.")
    if args.expression:
        parts[0] = args.expression
    parts[1] = [(args.dev_ms or parts[1][0]) * args.dev_scale]
    parts[2] = [(args.startup_ms or parts[2][0]) * args.startup_scale,
                args.startup_mib or parts[2][1]]
    parts[3] = [ms * args.peak_scale for ms in parts[3]]
    row = costs(parts)
    ranked, duel = project(field, row)
    print("Scenario  Expressiveness %g / %g / %g  Development %.3f ms  Startup %.3f ms / %.3f MiB"
          % (*parts[0], *parts[1], *parts[2]))
    print("          Peak %.3f ms  Extra memory %.3f MiB  Disk %.3f / %.3f MiB"
          % (row[3], row[4], *parts[5]))
    verdict = "draw" if abs(duel - 50) < data["draw"] else "win" if duel > 50 else "loss"
    print(f"Projected score  Racce #{ranked['racce'][0]} {ranked['racce'][1]:.3f}  "
          f"TAS #{ranked['tas'][0]} {ranked['tas'][1]:.3f}  Head to head {duel:.3f} {verdict}")
    print("Each row varies startup time alone and estimates the highest winning Peak time and its ratio to TAS.")
    print("Startup ms     #1 Peak ms / TAS      Duel Peak ms / TAS")
    for ms in sorted(set(args.startup_table + [parts[2][0]])):
        trial = row.copy()
        trial[2] = costs([[ms, parts[2][1]]])[0]
        thresholds = limits(field, trial, data["draw"])
        cells = ["           <0.0001" if x is None else f"{x:9.3f} / {x / tas[3]:5.2f}x"
                 for x in thresholds]
        print(f"{ms:10.3f}   {cells[0]}     {cells[1]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fight", nargs="?", help="JSON from arena.py fight racce --out data.json")
    parser.add_argument("--html", help="saved official homepage for offline use (default: live)")
    parser.add_argument("--skin", default="racce-native", help="fighter ID in the recording")
    parser.add_argument("--disk", nargs=2, type=ratio, metavar=("SHIP_MIB", "DEV_MIB"))
    parser.add_argument("--expression", nargs=3, type=ratio, metavar=("TOKENS", "GZIP_RATIO", "CHANGES"))
    parser.add_argument("--dev-ms", type=ratio, help="sum of one cold and ten warm loops")
    parser.add_argument("--startup-ms", type=ratio)
    parser.add_argument("--startup-mib", type=ratio)
    parser.add_argument("--startup-table", nargs="+", type=ratio, default=[0.2, 0.345, 0.5, 1, 2],
                        help="absolute first-answer times in ms for sensitivity analysis")
    for name in ("dev", "startup", "peak", "memory"):
        parser.add_argument(f"--{name}-scale", type=ratio, default=1,
                            help="multiply extra RSS before the floor" if name == "memory"
                            else "multiply elapsed time after overrides (default 1)")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError, StopIteration) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
