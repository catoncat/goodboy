"""Small same-host back-to-back measurements with upstream engine/clock.c.

Inputs and expected answers stay outside the programs. Use --seconds 1 or
more for the public warmup rule. For a faster probe --seconds 0 still sends all
24 seeds once to each program. This tool has no publication path.
"""
import argparse
import json
import statistics as stats
import subprocess
import tempfile
from pathlib import Path

def measure(clock, root, binary, requests, expected, seconds):
    (root / "in").write_text("".join(q + "\n" for q in requests))
    # Short probes of a slow implementation must also visit every input.
    least = max(5, len(requests)) if seconds else len(requests)
    cmd = [clock, root / "in", str(seconds), str(least), "30", root / "err", "--", binary]
    lines = subprocess.check_output(cmd, text=True, timeout=45).splitlines()
    times = []
    for i, line in enumerate(lines[:-1]):
        since, t, ans = line.split()
        want = expected[i % len(expected)]
        if ans != want and not (requests[0].startswith("nbody ") and len(ans)==8 and abs(int(ans,16)-int(want,16)) <= 1):
            raise ValueError(f"{binary} {requests[i % len(expected)]}: {ans} vs {want}")
        times.append(int(t))
    end = lines[-1].split()
    if end[-2:] != ["0","0"] or len(times) < least:
        raise ValueError(f"{binary} {requests[0]} {end} {(root / 'err').read_text()[-500:]}")
    return {"ns":stats.median(times[len(times)//2:]), "rss":int(end[3]),
            "startup":int(lines[0].split()[0]), "count":len(times)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clock", type=Path)
    parser.add_argument("numbers", type=Path)
    parser.add_argument("binaries", type=Path, nargs="+")
    parser.add_argument("--seconds",type=float, default=0)
    parser.add_argument("--rounds",type=int, default=1)
    parser.add_argument("--out",type=Path, required=True)
    args = parser.parse_args()
    expected = json.loads(args.numbers.read_text())["answers"]
    sizes = dict(line.split(" ",1) for line in Path("tests/sizes.txt").read_text().splitlines())
    names = [b.name for b in args.binaries]
    if len(names) != len(set(names)):
        parser.error("binary basenames must be distinct")
    with tempfile.TemporaryDirectory() as d:
        def ask(b, qs, wants, seconds=0):
            return measure(args.clock.resolve(), Path(d), b.resolve(), qs, wants, seconds)
        result = {k: {} for k in names}
        for b in args.binaries:
            result[b.name]["start"] = [ask(b, ["mix 2774813107 50"], ["4b52a0a6"]) for _ in range(7)]
        print(f"{'job':15}", *(f"{name:>12}" for name in names),flush=True)
        for i, (job,size) in enumerate(sizes.items()):
            qs = [f"{job} {2774813107+j*7919} {size}" for j in range(24)]
            for r in range(args.rounds):
                for b in (args.binaries if (r+i)%2 else args.binaries[::-1]):
                    data = ask(b, qs, expected[job], args.seconds)
                    result[b.name].setdefault(job,[]).append(data)
            print(f"{job:15}", *(f"{stats.median(r['ns'] for r in result[k][job])/1e6:12.4f}" for k in names),flush=True)
        for k in names:
            row = result[k]
            start = stats.median(r["startup"] for r in row["start"])/1e6
            mem = stats.median(r["rss"] for r in row["start"])
            peak = stats.geometric_mean(stats.median(r["ns"] for r in row[j]) for j in sizes)/1e6
            rss = stats.geometric_mean(max(1,(stats.median(r["rss"] for r in row[j])-mem)/2**20) for j in sizes)
            print(f"{k}: startup {start:.3f} ms / {mem/2**20:.3f} MiB, peak {peak:.4f} ms, extra {rss:.3f} MiB")
        args.out.write_text(json.dumps(dict(seconds=args.seconds,rounds=args.rounds,results=result), indent=1)+"\n")

if __name__ == "__main__":
    main()
