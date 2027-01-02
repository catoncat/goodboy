#!/usr/bin/env python3
"""Estimate the full-field impact of a paired, local Goodboy candidate fight.

python3 -B tools/candidate_score.py
python3 -B tools/candidate_score.py pair.json --dev-bytes -1048576 --app-bytes 6144
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from statistics import geometric_mean, median
import sys

if __package__:
    from .next_tas import EVIDENCE, MIB, TAS, aggregate, costs, ladder, local_model, raw, read, roster
else:
    from next_tas import EVIDENCE, MIB, TAS, aggregate, costs, ladder, local_model, raw, read, roster

OLD, NEW = "goodbase-native", "goodboy-native"
AXES = ("source", "dev", "startup", "peak", "memory", "disk")


def calibration(official=None):
    snapshot, prior, pr = map(read, ("field.json", "optimized.json", "tas6-summary.json"))
    field = roster(snapshot)
    ranked, _ = ladder(field)
    if [(k, skin, round(s, 1)) for k, (_, s, skin) in ranked.items()] != [
            (r["id"], r["skin"], r["score"]) for r in snapshot["ladder"]]:
        raise ValueError("cannot reproduce the published snapshot")
    groups = list(snapshot["groups"].values())
    if list(snapshot["groups"]) != pr["groups"]:
        raise ValueError("TAS group order changed")
    v5, = (s["parts"] for f in snapshot["fighters"] for s in f["skins"] if s["id"] == TAS)
    field["tas"] = {TAS: costs(pr["parts"])}
    if official:
        return field, groups, raw(official, NEW, groups, prior, pr)
    anchor = local_model(prior, groups, v5)
    anchor[0] = aggregate(read("submission/goodboy-fight.json"), groups, NEW)[0]
    pair = read("submission/goodboy-tas6-pair.json")["results"]

    def ns(key, job):
        return median(v["ns"] for v in pair[key][job])

    anchor[3] = [p * geometric_mean(ns("app", j) / ns("tas6", j) for j in jobs)
                 for p, jobs in zip(pr["parts"][3], groups, strict=True)]
    sizes = {k: int(v) for k, v in map(str.split, (EVIDENCE / "goodboy-disk.txt").read_text().splitlines())}
    anchor[5] = [p + (sizes["goodboy-" + k] - sizes["tas-" + k]) / MIB
                 for p, k in zip(v5[5], ("app", "dev"), strict=True)]
    return field, groups, anchor


def score(field, parts):
    row = costs(parts)
    ranked, fight = ladder({**field, "goodboy": {NEW: row}})
    rank, points, _ = ranked["goodboy"]
    tas = ranked["tas"][1]
    return rank, points, tas, points - tas, fight(row, field["tas"][TAS])


def effects(field, base, cases):
    _, points, _, gap, duel = score(field, base)
    print("Change in isolation         dScore    dGap    dDuel")
    for label, candidate in cases:
        _, p, _, g, d = score(field, candidate)
        print(f"{label:26s} {p-points:+7.4f} {g-gap:+7.4f} {d-duel:+7.4f}")


def marginal_cases(base):
    for name, axis, pos, factor in (
            ("source tokens -10%", 0, 0, .9), ("gzip ratio -10%", 0, 1, .9),
            ("change tokens -10%", 0, 2, .9), ("dev time -10%", 1, 0, .9),
            ("startup time -10%", 2, 0, .9), ("startup RSS -10%", 2, 1, .9),
            ("one job time -10%", 3, 0, .9 ** .25),
            ("all jobs time -10%", 3, None, .9), ("memory to floor", 4, None, 0),
            ("app +10 KiB", 5, 0, 1 + 10240 / MIB / base[5][0]),
            ("dev kit +1 MiB", 5, 1, 1 + 1 / base[5][1]), ("dev kit -50%", 5, 1, .5)):
        case = deepcopy(base)
        for j in range(len(case[axis])) if pos is None else [pos]:
            case[axis][j] = max(1 if axis == 4 else 0, base[axis][j] * factor)
        yield name, case


def validate(data):
    ref = read("submission/goodboy-fight.json")
    for key in ("schema", "rules", "answers"):
        if data[key] != ref[key]:
            raise ValueError(f"{key} differs from the calibrated fixture")
    if data["rounds"] < 1:
        raise ValueError("no paired rounds")
    for skin in (OLD, NEW):
        if skin not in data["fighters"] or data["absent"].get(skin):
            raise ValueError(f"missing or failed {skin}")


def transfer(base, before, after, byte_deltas, retention=1):
    # Match the published aggregation order before taking local relative effects.
    projected = [after[0]]
    for i in range(1, 5):
        axis = []
        for a, x, y in zip(base[i], before[i], after[i], strict=True):
            ratio = y / x
            if ratio <= 0:
                raise ValueError("nonpositive local measurement")
            if ratio < 1:
                ratio = ratio ** retention
            axis.append(max(1 if i == 4 else 0, a * ratio))
        projected.append(axis)
    projected.append([x + n / MIB for x, n in zip(base[5], byte_deltas, strict=True)])
    costs(projected)
    return projected


def isolate(base, candidate):
    for i, name in enumerate(AXES):
        case = base.copy()
        case[i] = candidate[i]
        yield name, case


def show(label, result, reference):
    rank, points, tas, gap, duel = result
    print(f"{label:24s} {rank:2d} {points:7.3f} {tas:7.3f} {gap:+7.3f} {duel:7.3f} "
          f"{points-reference[1]:+8.4f} {gap-reference[3]:+8.4f}")


def evaluate(data, field, groups, anchor, deltas):
    validate(data)
    before, after = (aggregate(data, groups, skin) for skin in (OLD, NEW))
    if anchor[0] != before[0]:
        print("WARNING incumbent source differs from the anchor. Reusing its timing and disk estimates.")
    base = [before[0], *anchor[1:]]
    candidate, half, lost = (transfer(base, before, after, deltas, k) for k in (1, .5, 0))
    reference = score(field, base)
    print(f"Paired rounds {data['rounds']}, signed bytes app {deltas[0]:+d}, dev {deltas[1]:+d}")
    print("Local measured costs (disk uses the supplied byte offsets)")
    for i, name in enumerate(AXES[:5]):
        print(f"  {name:8s} {before[i]} -> {after[i]}")
    print("Scenario                 Rank Goodboy    TAS     Gap    Duel   dScore     dGap")
    show("incumbent", reference, reference)
    results = [score(field, p) for p in (candidate, half, lost)]
    for label, result in zip(("candidate", "half runtime gains", "no runtime gains"), results):
        show(label, result, reference)
    # Check each round independently. Subsamples are scenarios, not confidence bounds.
    gaps = []
    for i in range(data["rounds"]):
        runs = [dict(r, round=0) for r in data["runs"] if r["round"] == i]
        single = dict(data, runs=runs, rounds=1)
        old, new = (aggregate(single, groups, skin) for skin in (OLD, NEW))
        gaps.append(score(field, transfer(base, old, new, deltas))[3] - reference[3])
    print(f"Individual-round dGap range {min(gaps):+.4f} to {max(gaps):+.4f}")
    effects(field, base, isolate(base, candidate))
    if results[0][3] <= reference[3] or results[0][1] <= reference[1]:
        decision = "HOLD. Full estimate does not improve both score and TAS gap."
    elif min(gaps) <= 0 or results[1][3] <= reference[3]:
        decision = "RETEST. A paired round or half-gain scenario erases the advantage."
    elif results[2][3] < reference[3]:
        decision = "RETEST. The candidate relies on measured runtime gains to pay for regressions."
    elif len(gaps) == 1:
        decision = "PROMISING. Repeat the pair before relying on a single round."
    else:
        decision = "FAVOR. All paired rounds improve the gap and no-gain stress preserves it."
    print(decision)
    print("Stress keeps source, disk and regressions. Favorable ratios on dev, startup, peak and")
    print("memory components are square-rooted or reset to 1 after grouped aggregation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", nargs="?", type=Path, help="one arena fight with goodbase-native and goodboy-native")
    parser.add_argument("--dev-bytes", type=int, default=0, help="new minus old development package size")
    parser.add_argument("--app-bytes", type=int, default=0, help="new minus old app size")
    parser.add_argument("--anchor", type=Path, help="optional incumbent Goodboy CI fight JSON with Docker disk")
    args = parser.parse_args()
    if not args.pair and (args.dev_bytes or args.app_bytes):
        parser.error("byte deltas require a paired fight")
    if str(args.pair) == str(args.anchor) == "-":
        parser.error("only one input can use stdin")
    try:
        field, groups, base = calibration(args.anchor)
        print("Scenario only. Frozen 33-language field with TAS v6 from PR #44 (one round).")
        if not args.anchor:
            print("Peak uses the local Goodboy/TAS v6 pair. Dev, startup, memory and disk use v5 calibration.")
        if args.pair:
            data = json.loads(sys.stdin.buffer.read() if str(args.pair) == "-" else args.pair.read_bytes())
            evaluate(data, field, groups, base, (args.app_bytes, args.dev_bytes))
        else:
            rank, points, tas, gap, duel = score(field, base)
            print(f"Anchor #{rank} Goodboy {points:.3f}, TAS {tas:.3f}, gap {gap:+.3f}, duel {duel:.3f}")
            effects(field, base, marginal_cases(base))
    except (KeyError, ValueError, OSError, ZeroDivisionError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
