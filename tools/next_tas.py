"""Replay the TAS v6 scenario offline. Raw arguments take arena.py fight JSON, not ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from .ladder import ladder, roster
    from .project import MIB, aggregate, costs
else:
    from ladder import ladder, roster
    from project import MIB, aggregate, costs


EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
TAS = "tas-tas"


def read(filename):
    return json.loads((EVIDENCE / filename).read_bytes())


def raw(path, skin, groups, baseline, summary):
    contents = sys.stdin.buffer.read() if str(path) == "-" else path.read_bytes()
    data = json.loads(contents)
    if skin not in data["fighters"] or data["absent"].get(skin):
        raise ValueError(f"{path} has no successful {skin} entry")
    for key in ("rules", "answers"):
        if data[key] != baseline[key]:
            raise ValueError(f"{path} has incompatible {key} for the frozen field")
    if data["rounds"] < 1 or not data["fighters"][skin]["disk"]:
        raise ValueError(f"{path} needs at least one round and Docker disk measurements")
    machine = data["machine"]
    if any(machine[k] != summary[k] for k in ("cpu", "arch", "cpus")):
        raise ValueError(f"{path} does not match the reference CPU, architecture and core count")
    parts = aggregate(data, groups, skin)
    digest = hashlib.sha256(contents).hexdigest()
    version = data["fighters"][skin]["version"]
    print(f"{skin}: {version}, {data['rounds']} round(s), {machine.get('ci_run') or 'user-supplied'}")
    print(f"  SHA-256 {digest}")
    if skin == TAS:
        if version != summary["version"]:
            raise ValueError("expected the TAS version used for PR #44")
        if digest == summary["sha256"]:
            if parts != summary["parts"]:
                raise ValueError("the original PR artifact no longer reproduces the saved summary")
            print("  Verified original tas.json digest and all six sets of measurements.")
        else:
            print("  New TAS recording, not the byte-identical PR #44 artifact.")
    return parts


def local_model(baseline, groups, reference):
    # Keep the historical Racce recording anchored to its actual opponent, TAS v5.
    r, t = (aggregate(baseline, groups, ident) for ident in ("racce-native", TAS))
    disk = dict((k, int(v)) for k, v in map(str.split, (EVIDENCE / "disk-optimized.txt").read_text().splitlines()))
    parts = [r[0]]
    for i in range(1, 5):
        parts.append([max(1 if i == 4 else 0, a * x / y)
                      for a, x, y in zip(reference[i], r[i], t[i], strict=True)])
    parts.append([a + (disk["racce-" + key] - disk["tas-" + key]) / MIB
                  for a, key in zip(reference[5], ("app", "dev"), strict=True)])
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tas", type=Path, help="raw tas.json from PR #44, or - for stdin")
    parser.add_argument("--goodboy", type=Path, help="raw Goodboy PR JSON, or - for stdin")
    parser.add_argument("--skin", default="goodboy-native", help="skin ID inside --goodboy")
    args = parser.parse_args()
    if str(args.tas) == str(args.goodboy) == "-":
        parser.error("only one input can use stdin")
    snapshot, baseline, summary = map(read, ("field.json", "optimized.json", "tas6-summary.json"))
    field = roster(snapshot)
    ranked, _ = ladder(field)
    if [(k, skin, round(score, 1)) for k, (_, score, skin) in ranked.items()] != [
            (x["id"], x["skin"], x["score"]) for x in snapshot["ladder"]]:
        raise ValueError("published ladder could not be reproduced")
    if list(snapshot["groups"]) != summary["groups"]:
        raise ValueError("unexpected group order")
    groups = list(snapshot["groups"].values())
    ref = next(s["parts"] for f in snapshot["fighters"] for s in f["skins"] if s["id"] == TAS)
    print(f"Scenario only | {len(field)} published languages verified | {snapshot['measured']['date']}")
    if not args.tas:
        print(f"TAS PR #44 saved summary, {summary['rounds']} round(s) | {summary['run']}")
    v6 = raw(args.tas, TAS, groups, baseline, summary) if args.tas else summary["parts"]
    if args.goodboy:
        candidate = raw(args.goodboy, args.skin, groups, baseline, summary)
        print("Goodboy uses supplied measurements directly. No TAS-relative scaling.")
    else:
        candidate = local_model(baseline, groups, ref)
        print("Candidate is the historical Racce proxy calibrated against v5, not a Goodboy PR measurement.")
    print("Parts: source, dev ms, startup ms/MiB, peak ms, extra MiB, disk MiB")
    print("Candidate", [[round(x, 4) for x in axis] for axis in candidate])
    print("TAS v6   ", v6)
    print("Opponent  Peak ms  TAS alone*  Candidate rank/score  TAS rank/score  Gap      Duel")
    for label, parts in (("TAS v5", ref), ("TAS v6", v6)):
        rival = costs(parts)
        scenario = {**field, "tas": {TAS: rival}}
        alone, _ = ladder(scenario)
        challenger = costs(candidate)
        ranked, fight = ladder({**scenario, "goodboy": {args.skin: challenger}})
        rank, score, _ = ranked["goodboy"]
        trank, other, _ = ranked["tas"]
        print(f"{label:8} {rival[3]:7.4f}     {alone['tas'][1]:7.3f}          #{rank} {score:7.3f}"
              f"         #{trank} {other:7.3f}   {score-other:+6.3f}  {fight(challenger, rival):6.3f}")
    print("* TAS score before adding the candidate. All scores above are recomputed, not CI standings.")


if __name__ == "__main__":
    main()
