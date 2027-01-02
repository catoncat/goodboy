#!/usr/bin/env python3
"""Simulate a new language against the current CompilerBench field, without running site code.

Use --html snapshot.html for a repeatable offline run. Ratios multiply TAS's
geometric mean per axis. For example --peak 0.8 means 20% less elapsed time.
The scoring and aggregation rules are in the upstream engine/score.py and
engine/roster.py at https://github.com/CompilerBench/leaderboards.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path
from statistics import fmean
from urllib.request import urlopen

URL = "https://compilerbench.github.io/leaderboards/"
AXES = ("expressiveness", "dev-loop", "startup", "peak", "memory", "disk")
WEIGHTED = (1, 3, 4)


def read_snapshot(path):
    if path is None:
        with urlopen(URL, timeout=15) as response:
            html = response.read().decode()
    else:
        html = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    script = re.search(r'<script\b[^>]*\bid=["\']arena-data["\'][^>]*>(.*?)</script>', html, re.S)
    if not script:
        raise ValueError("expected the CompilerBench homepage with an arena-data script")
    data = json.loads(script[1])
    if tuple(a["id"] for a in data["axes"]) != AXES:
        raise ValueError("CompilerBench axes have changed, check engine/roster.py")
    return data


def roster(data):
    field = {}
    for fighter in data["fighters"]:
        for skin in fighter["skins"]:
            if "loads" in skin:
                # Published loads are natural logarithms of the six aggregate costs.
                costs = tuple(map(math.exp, skin["loads"]))
                if len(costs) != len(AXES) or not all(0 < x < math.inf for x in costs):
                    raise ValueError(f"invalid costs for {skin['id']}")
                field.setdefault(fighter["id"], {})[skin["id"]] = costs
    if "tas" not in field or "racce" in field:
        raise ValueError("expected a measured TAS and no existing Racce entry")
    return field


def ladder(field):
    # Recompute the field averages after insertion. Each language contributes
    # its cheapest skin separately for each weighted axis.
    usual = {i: round(fmean(min(row[i] for row in skins.values())
                            for skins in field.values()), 3) for i in WEIGHTED}

    def fight(a, b):
        weights = [math.hypot(1, max(x, y) / usual[i]) if i in usual else 1
                   for i, (x, y) in enumerate(zip(a, b))]
        return fmean([100 / (1 + x / y) for x, y in zip(a, b)], weights)

    # Average over a rival's skins first, so each rival language counts once.
    scores = {key: fmean(fmean(fight(row, rival) for rival in rivals.values())
                         for other, rivals in field.items() if other != lang)
              for lang, skins in field.items() for key, row in skins.items()}
    best = {lang: min(skins, key=lambda k: (-scores[k], k)) for lang, skins in field.items()}
    order = sorted(field, key=lambda lang: (-scores[best[lang]], lang))
    return {lang: (rank, scores[best[lang]], best[lang]) for rank, lang in enumerate(order, 1)}, fight


def scenarios(data, field, baseline):
    yield "same as TAS", {}
    groups = list(data["groups"].values())
    # One job in the first group, assuming a constant speedup in every round.
    yield f"{groups[0][0]} only, 2x faster", {"peak": 0.5 ** (1 / len(groups) / len(groups[0]))}
    for axis in AXES:
        yield f"{axis} x0.8", {axis: 0.8}
    yield "dev x0.7, peak x1.2", {"dev-loop": 0.7, "peak": 1.2}
    if "crystal" in field:
        crystal = field["crystal"][baseline["crystal"][2]]
        tas = field["tas"][baseline["tas"][2]]
        yield "Crystal expressiveness", {"expressiveness": crystal[0] / tas[0]}


def run(data, ratios):
    field = roster(data)
    baseline, _ = ladder(field)
    expected = [(row["id"], row["skin"], row["score"]) for row in data["ladder"]]
    if [(lang, skin, round(score, 1)) for lang, (_, score, skin) in baseline.items()] != expected:
        raise ValueError("could not reproduce the published ladder, check engine/score.py")
    tas = field["tas"][baseline["tas"][2]]
    measured = data["measured"]
    print(f"{measured['date']}  {measured['cpu']}  {measured['rounds']} rounds  "
          f"{len(field)} languages verified  TAS #{baseline['tas'][0]} {baseline['tas'][1]:.3f}")
    print("Racce simulation. Ratios scale each cost. Lower is better. Language IDs break ties.")
    print(f"{'Scenario':<25} {'Racce':>11} {'TAS':>11}   Racce vs TAS")
    cases = [("custom", ratios)] if ratios else scenarios(data, field, baseline)
    for label, factors in cases:
        row = [cost * factors.get(axis, 1) for axis, cost in zip(AXES, tas)]
        if not all(0 < value < math.inf for value in row):
            raise ValueError("cost ratio outside supported numeric range")
        note = ""
        if row[4] < 1:
            row[4] = 1
            note = "  (memory floored at 1 MiB)"
        ranked, fight = ladder({**field, "racce": {"racce": row}})
        rank, score, _ = ranked["racce"]
        trank, tscore, tskin = ranked["tas"]
        duel = fight(row, field["tas"][tskin])
        result = "draw" if abs(duel - 50) < data["draw"] else "win" if duel > 50 else "loss"
        print(f"{label:<25} #{rank:>2} {score:7.3f} #{trank:>2} {tscore:7.3f}   {duel:6.3f} {result}{note}")


def ratio(value):
    number = float(value)
    if not 0 < number < math.inf:
        raise argparse.ArgumentTypeError("ratios must be finite and positive")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", help="saved homepage HTML, or - for stdin (default: live website)")
    for axis in AXES:
        parser.add_argument("--" + axis, dest=axis, type=ratio, metavar="RATIO",
                            help=f"{axis} cost relative to TAS (default 1)")
    args = vars(parser.parse_args())
    try:
        run(read_snapshot(args.pop("html")), {k: v for k, v in args.items() if v is not None})
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
