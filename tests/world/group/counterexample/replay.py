"""Build the native observer locally. Check the saved evidence or print a full run."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TRIAL, SPLIT = (HERE / "pair.in").read_text().splitlines()
tag, focus, bit, calls, *masks = SPLIT.split()
N = len(masks)
F, BIT = int(focus), int(bit)
SITE, SWITCH = divmod(BIT, 6)
assert tag == "split" and TRIAL.split()[-1] == focus and N == 40
assert 0 <= SITE < N and all(0 <= int(x) < 64 for x in masks)
assert not int(masks[SITE]) & (1 << SWITCH)

# Only the host schedule varies. Each pair is (day, actor).
CASES = {"A": (0,), "B": (1,), "late1": (1, 1, 35), "late5": (1, 5, 35),
         "late56": (1, 5, 35, 6, 35), "late19": (1, 19, 34),
         "late23": (1, 23, 34), "late26": (1, 26, 0)}

# A display filter on the journal, never supplied to the world or planner.
WINDOWS = {
    "A": {1:[35,36], 2:[35], 3:[35], 9:[0,32], 10:[31], 11:[31,35],
          12:[35], 13:[31,34], 17:[2,34]},
    "B": {1:[31,32,34,35,36,37], 2:[34,36], 3:[36], 5:[34,35], 6:[34],
          7:[34,36], 9:[32,34], 10:[27,31], 11:[27,31], 13:[31,34], 14:[34], 15:[34],
          16:[36], 17:[29,31,32,33,34], 18:[34], 19:[27,30,34], 20:[2,29,30,34,37],
          21:[2,5,34], 22:[2,4,32,34,35,36,38], 23:[2,4,34,35,38],
          24:[0,1,2,34,38], 25:[1,2,34,35,38], 26:[0,1,2,34,38]},
    "late1": {2:[31,34,35], 5:[35]},
    "late5": {6:[35], 7:[34], 26:[38], 34:[38], 35:[38]},
    "late56": {7:[35], 13:[31,34]},
    "late19": {19:[30], 20:[34], 32:[38], 39:[38], 40:[38]},
    "late23": {23:[35,38], 24:[38], 25:[38]},
    "late26": {26:[38], 27:[38], 28:[38]},
}

def cell(c):
    k, i = divmod(c, N)
    if k < 9:
        return "coin field oven grain loaf credit meals shifts skill".split()[k] + str(i)
    edge, actor = divmod(k - 9, N)
    return f"{('regular', 'owes')[edge]}({actor},{i})"

def analyze(label, raw, summary, trace):
    # Match the read/write set of each entry proposal against earlier writes.
    # Validation is by stamp, so a restored cell still counts as touched.
    day = 0
    rev = 1
    seen = {}
    actions = []
    excerpts = {}
    stamps = {}
    delays = []
    pending = {}
    daily = []
    arm, *edits = CASES[label]
    for line in raw.splitlines():
        kind, *w = line.split()
        if kind == "forecast":
            forecast = w
        elif kind == "sleep":
            delays.extend(map(int, w))
        elif kind == "P":
            d, i = map(int, w[:2])
            pending[d, i] = w[2:6], list(map(int, w[6:]))
        elif kind == "D":
            d, base, count, conflicts, retries, clips = map(int, w)
            assert d == day+1 and base == rev and clips == 0
            assert sum(k[0] == d for k in pending) == count + conflicts
            daily.append((count, retries, clips))
            day = d
            seen = {}
        elif kind == "A":
            d, r, i = map(int, w[:3])
            assert d == day and r == rev+1
            rev = r
            op, peer, goal, steps = w[3:7]
            peer = int(peer)
            old, touched = pending[d, i]
            clash = next((c for c in touched if c in seen), None)
            assert (clash is not None) == bool(int(w[7]))
            assert clash is not None or old == w[3:7]
            actions.append((d, i, op, peer))
            writes = [tuple(map(int, p.split("="))) for p in w[8:]]
            if i in WINDOWS[label].get(d, []):
                retry = "-" if clash is None else f"{cell(clash)}@{seen[clash]}"
                cells = " ".join(f"{cell(c)}={v}" for c,v in writes)
                excerpts[d, i] = (f"{label}\t{d}\t{r}\t{i}\t{old[0]}/{old[1]}\t{retry}\t"
                             f"{op}/{peer}\t{goal}/{steps}\t{cells}")
            for c, _ in writes:
                seen[c] = r
                stamps.setdefault((d,c), []).append((i,r))
        elif kind == "first":
            first = w
        elif kind == "result":
            assert list(map(int,w[:3])) == [arm, F, int(first[F])] and w[-1] == "0"
    for d, actors in WINDOWS[label].items():
        for i in actors:
            if (d, i) in excerpts:
                trace.append(excerpts[d, i])
                continue
            # A requested observation may have no commit. Actors settle in
            # ascending row order in this single standing-intent program.
            entry = retry = "-"
            if (d, i) in pending:
                old, touched = pending[d, i]
                entry = f"{old[0]}/{old[1]}"
                for c in touched:
                    prior = [r for j,r in stamps.get((d,c), []) if j < i]
                    if prior:
                        retry = f"{cell(c)}@{prior[-1]}"
                        break
                assert retry != "-"
            trace.append(f"{label}\t{d}\t-\t{i}\t{entry}\t{retry}\t-\t-\t-")
    assert day == 96 and len(first) == len(forecast) == N and delays == edits
    assert len(actions) == sum(row[0] for row in daily)
    assert edits or "live matched" in raw.splitlines()
    orders = [(d,i) for d,i,op,j in actions if op == "Order" and j == F]
    deliveries = [(d,j) for d,i,op,j in actions if op == "Deliver" and i == F]
    before = int(first[F]) or day
    def fmt(items, last=96):
        return " ".join(f"{d}/{i}" for d,i in items if d <= last) or "-"
    summary.extend([f"[{label}] arm={arm} skip(day/actor)={fmt(list(zip(edits[::2], edits[1::2])))}",
                    f"days={day} max_daily_clips={max(row[2] for row in daily)} commits={len(actions)} "
                    f"focus_proposals={sum(i==F for d,i in pending)} focus_commits={sum(i==F for d,i,_,_ in actions)}",
                    f"orders_to_focus={len(orders)} by_buyer={dict(sorted(Counter(i for _,i in orders).items()))}",
                    f"through_first_skill orders(day/buyer)={fmt(orders, before)} deliveries(day/customer)={fmt(deliveries, before)}",
                    f"focus_first_skill={first[F]} native_stdout_sha256={sha256(raw.encode()).hexdigest()}"])
    if not edits:
        summary.extend(["forecast " + " ".join(forecast), "first " + " ".join(first), "live matched"])
    summary.append("")
    return forecast

def evidence(run):
    summary = [TRIAL, f"focus={F} site={SITE} switch={SWITCH} mask={masks[SITE]}->{int(masks[SITE]) | (1 << SWITCH)}",
               "settle days=1..96 depth=3 limit=4096. First day 0 means absent through day 96.", ""]
    trace = ["case\tday\trev\tactor\tentry/peer\tstale_cell@last_rev\tcommit/peer\tgoal/length\tcommitted_values"]
    baseline = {}
    forecasts = []
    for label, args in CASES.items():
        raw = run(*args)
        forecasts.append(analyze(label, raw, summary, trace))
        if len(args) == 1:
            baseline[args[0]] = raw
        else:
            day = args[1]
            def prefix(text):
                return [s for s in text.splitlines() if s.startswith(("A ", "D ", "P ")) and int(s.split()[1]) < day]
            assert prefix(raw) == prefix(baseline[args[0]])
    assert all(x == forecasts[0] for x in forecasts)
    return {"evidence.in":"\n".join(summary), "trace.tsv":"\n".join(trace)+"\n"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Goodboy checkout with build/goodboy")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true", help="replace saved evidence")
    mode.add_argument("--raw", nargs="+", type=int, help="arm followed by optional day actor pairs")
    args = parser.parse_args()
    root = args.root.resolve()
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, TMPDIR=temp, CLANG_MODULE_CACHE_PATH=temp+"/modules")
        binary = Path(temp) / "observe"
        examples = root / "examples"
        wide = Path(temp) / "wide.boy"
        wide.write_text((examples / "delta_union.boy").read_text().replace("limit 180u", "limit 4096u"))
        compiler = root / "build/goodboy"
        runner = examples / "delta_trials.boy"
        subprocess.run([compiler, "release", binary, wide, runner, HERE / "trace.boy"],
                       env=env, check=True)
        searcher = Path(temp) / "search"
        subprocess.run([compiler, "release", searcher, wide, runner, examples / "refute.boy"],
                       env=env, check=True)
        generated = subprocess.check_output([searcher, "guided", "0", "settle", "split"], text=True)
        assert generated.splitlines() == [TRIAL, SPLIT]
        def run(arm, *pauses):
            cmd = [binary, focus, bit, str(arm), *masks, *map(str, pauses)]
            return subprocess.check_output(cmd, text=True, cwd=HERE, env=env)
        if args.raw:
            print(run(*args.raw), end="")
            return
        for name, data in evidence(run).items():
            file = HERE / name
            if args.record:
                file.write_text(data)
            elif file.read_text() != data:
                raise SystemExit(f"changed evidence in {name}")
            print(name, "recorded" if args.record else "matched")

if __name__ == "__main__":
    main()
