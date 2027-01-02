"""Measure verified first answers, with balanced launch order and path controls.

Run from a writable scratch directory on one idle Linux core. Every launch is
a new process. "fresh" means a new ordinary file copy, not a cold OS cache.
"""
import argparse
import json
import math
import random
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path

MODES = ("original", "matched", "renamed", "fresh")


def sample(clock, root, exe):
    cmd = [clock, root / "query", "0", "5", "10", root / "err", "--", exe]
    out = subprocess.check_output(cmd, text=True, timeout=15).splitlines()
    reply, end = (line.split() for line in out)
    if reply[2] != "4b52a0a6" or end[0] != "end" or end[-2:] != ["0", "0"]:
        raise RuntimeError((exe, out, (root / "err").read_text()[-500:]))
    return int(reply[0]), int(end[3])


def probe(clock, root, programs, cycles):
    (root / "query").write_text("mix 2774813107 50\n")
    rng = random.Random(547)
    data = []
    paths = {}
    for i, exe in enumerate(programs):
        folder = root / str(i)
        folder.mkdir()
        app = folder / "app"
        shutil.copyfile(exe, app)
        app.chmod(0o700)
        (folder / "tas").hardlink_to(app)
        paths[exe] = {"original": exe, "matched": app, "renamed": folder / "tas",
                      "fresh": folder / "new"}
        sample(clock, root, app)
        sample(clock, root, exe)
    # Alternate ABBA and BAAB within each time window. Shuffle path conditions
    # too, so a change in host load does not masquerade as a path effect.
    for cycle in range(cycles):
        for kind in rng.sample(MODES, len(MODES)):
            order = rng.sample(programs, len(programs))
            for seq in (order, order[::-1]):
                for pos, exe in enumerate(seq):
                    path = paths[exe][kind]
                    if kind == "fresh":
                        path.unlink(missing_ok=True)
                        shutil.copyfile(exe, path)
                        path.chmod(0o700)
                    ns, rss = sample(clock, root, path)
                    data.append([kind, cycle, pos, exe.name, ns, rss])
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clock", type=Path)
    parser.add_argument("programs", nargs="+", type=Path)
    parser.add_argument("--cycles", type=int, default=32)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--bursts", action="store_true",
                        help="time five consecutive launches of each executable, in shuffled order")
    args = parser.parse_args()
    programs = [p.resolve() for p in args.programs]
    if args.cycles < 6 or len({p.name for p in programs}) != len(programs):
        parser.error("use at least six cycles and distinct executable names")
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        if args.bursts:
            root = Path(tmp)
            (root / "query").write_text("mix 2774813107 50\n")
            rng = random.Random(4325)
            bursts = []
            for _ in range(args.cycles):
                order = programs.copy()
                rng.shuffle(order)
                bursts.append({p.name: [sample(args.clock.resolve(), root, p)[0] for _ in range(5)]
                               for p in order})
            for p in programs:
                us = statistics.median(statistics.median(row[p.name]) for row in bursts) / 1000
                print(f"{p.name} median of five-launch medians: {us:.2f} us")
            if args.out:
                args.out.write_text(json.dumps(bursts) + "\n")
            return
        data = probe(args.clock.resolve(), Path(tmp), programs, args.cycles)
    print("path       binary       us_p25  us_p50  us_p75  first  last  KiB_p50")
    for kind in MODES:
        for exe in programs:
            rows = [r for r in data if r[0] == kind and r[3] == exe.name]
            times = [r[4] / 1000 for r in rows]
            q = statistics.quantiles(times, n=4)
            bypos = [statistics.median([r[4] / 1000 for r in rows if r[2] == pos])
                     for pos in (0, len(programs)-1) if any(r[2] == pos for r in rows)]
            pos = (" ".join(f"{v:6.1f}" for v in bypos) if bypos else "    n/a    n/a")
            print(f"{kind:10} {exe.name:11}", *(f"{v:7.2f}" for v in q), pos,
                  f"{statistics.median(r[5] for r in rows)/1024:7.1f}")
        if len(programs) == 2:
            paired = [0.0] * args.cycles
            for mode, cycle, _, name, ns, _ in data:
                if kind == mode:
                    paired[cycle] += (1 if name == programs[0].name else -1) * ns / 2000
            paired.sort()
            n = len(paired)
            tail = 0
            mass = 1
            while mass * 40 <= 2**n:
                tail += 1
                mass += math.comb(n, tail)
            print(f"  paired difference (first minus second), us: "
                  f"{statistics.median(paired):.2f} [{paired[tail]:.2f}, {paired[-1-tail]:.2f}]")
    if args.out:
        args.out.write_text(json.dumps({"fields": ["path", "cycle", "position", "binary",
                                                    "ns", "rss_bytes"], "rows": data}) + "\n")


if __name__ == "__main__":
    main()
