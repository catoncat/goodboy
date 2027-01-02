"""Replay the two release binary duels and test the effect of Peak alone."""
from statistics import geometric_mean as gm, median
from next_tas import TAS, costs, ladder, local_model, read, roster


def timings(file, groups):
    data = read("submission/" + file + ".json")
    if data["seconds"] < 1:
        raise ValueError("This report requires at least one second per timed job")
    jobs = [job for group in groups for job in group]
    def row(samples):
        if set(samples) != {*jobs, "start"}:
            raise ValueError("Incomplete job set")
        for job in jobs:
            if len(samples[job]) != data["rounds"] or min(r["count"] for r in samples[job]) < 5:
                raise ValueError(f"Incomplete reading for {job}")
        return {j: median(r["ns"] for r in samples[j])/1e6 for j in jobs}
    mine = row(data["results"]["app"])
    rival, = (row(x) for k, x in data["results"].items() if k != "app")
    ratios = {k: rival[k]/mine[k] for k in jobs}
    best = max(ratios, key=ratios.get)
    print(f"  Peak ms, Goodboy {gm(mine.values()):.4f} vs TAS {gm(rival.values()):.4f}")
    print(f"  Speed ratio {gm(ratios.values()):.4f}x, lower time in {sum(r>1 for r in ratios.values())}/{len(jobs)}")
    print(f"  Excluding {best} from both: {gm(r for j,r in ratios.items() if j!=best):.4f}x")
    print("  Slower:", ", ".join(f"{j} +{(1/r-1)*100:.1f}%" for j,r in ratios.items() if r < 1))
    return ratios, best


def main():
    snapshot = read("field.json")
    groups = list(snapshot["groups"].values())
    field = roster(snapshot)
    v5, = (s["parts"] for f in snapshot["fighters"] for s in f["skins"] if s["id"] == TAS)
    v6 = read("tas6-summary.json")["parts"]
    base = local_model(read("optimized.json"), groups, v5)
    print("Measured pair times. Score scenarios hold the other five axes at historical estimates.")
    for label, file, ref in (("v5", "goodboy-pair", v5), ("v6", "goodboy-tas6-pair", v6)):
        print(f"TAS {label}")
        ratios, best = timings(file, groups)
        for scenario, scale in (("pair", ratios), ("tie best", {**ratios, best:1}),
                                ("tie all", dict.fromkeys(ratios, 1))):
            peak = [time/gm(scale[j] for j in group)
                    for group, time in zip(groups, ref[3], strict=True)]
            candidate = costs([*base[:3], peak, *base[4:]])
            ranks, _ = ladder({**field, "tas":{TAS:costs(ref)}, "goodboy":{"goodboy-native":candidate}})
            rank, score, _ = ranks["goodboy"]
            other = ranks["tas"][1]
            print(f"  Simulated {scenario:8} #{rank} {score:.3f} vs {other:.3f} ({score-other:+.3f})")


if __name__ == "__main__":
    main()
