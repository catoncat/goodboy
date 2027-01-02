"""Learn from one-move experiments before collecting evaluation labels."""
import sys
from wells import respond, seed
import hashlib
import os
from itertools import combinations, product
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[2]
sites = range(16)
opening = set(sites[::4])

def bits(on):
    return "".join(str(int(i in on)) for i in sites)

train = [bits(opening)] + [bits(opening ^ {i, j}) for i in sorted(opening)
                          for j in sites if j not in opening]
known = set(train)
held = [x for c in combinations(sites, len(opening)) if (x := bits(c)) not in known]
assert len(known) == len(train) == 49 and len(held) == 1771

def views(layouts):
    # Present every raw column, starting at the actor being queried.
    return [s[i:] + s[:i] for s in layouts for i in sites]

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def run(*args, data=""):
    return subprocess.check_output(args, cwd=tmp, input=data, text=True,
                                   env=dict(os.environ, TMPDIR=tmp))

def learn(rows, queries, *args):
    return run("./discover", *args, data="\n".join([str(len(rows)), *rows, *queries, ""]))

def controls():
    xs = ["".join(x) for x in product("01", repeat=5)]
    # An asymmetric implication on unrelated columns, then a three-way dependency.
    ys = [str(int(x[0] > x[3])) for x in xs]
    log, pred = learn([x+y for x,y in zip(xs,ys)], xs).split("frozen\n")
    assert "test 0 3 mask 11 " in log and pred.strip() == "".join(str(int(y=="0")) for y in ys)
    parity = [x + str(x[:3].count("1") % 2) for x in xs]
    assert learn(parity, xs).endswith("unresolved 16\n")

def observe(mode, layouts):
    labels = run("./pulses", mode, data="\n".join(layouts)+"\n").splitlines()
    assert len(labels) == len(layouts) and all(len(y) == len(sites) for y in labels)
    return labels

def freeze(mode):
    labels = observe(mode, train)
    rows = [x+y for x,y in zip(views(train), "".join(labels))]
    log, pred = learn(rows, views(train + held)).split("frozen\n")
    expected = "".join(str(int(y=="0")) for y in "".join(labels))
    assert pred.startswith(expected)
    learned = pred[len(rows):].strip()
    single = learn(rows, [], "single").strip().splitlines()[-1]
    pairs = "".join(x+"\n"+y+"\n" for x,y in zip(train, labels))
    old = run("./groups", "x", data=pairs+"".join(x+"\n?\n" for x in held))
    baseline = "".join(r.split()[-1] for r in old.splitlines() if r.startswith("forecast "))
    assert all(len(p) == len(held)*len(sites) and set(p) <= set("01") for p in (baseline, learned))
    record = (f"{mode} training {digest(pairs)}\nunary only: {single}\n{log}"
              f"baseline {digest(baseline)}\nlearned {digest(learned)}\n")
    assert learned != "" and "unresolved" not in log
    # Feed every possible raw 16-bit neighborhood to the frozen tests.
    # Rotating a layout makes this equivalent to checking every tap.
    all_rows = [format(i, "016b") for i in range(65536)]
    all_log, full = learn(rows, all_rows).split("frozen\n")
    assert all_log == log
    return record, (baseline, learned), full.strip()

def score(mode, predictions, full):
    truth = "".join(observe(mode, held))
    for method, p in zip(("groups", "discover"), predictions):
        errors = sum(a == b == "1" for a,b in zip(p, truth))
        missed = sum(a == b == "0" for a,b in zip(p, truth))
        print(mode, method, "silent", truth.count("0"), "predicted", p.count("1"),
              "false", errors, "missed", missed)

        assert errors == 0
        assert missed == (2124 if mode == "xor" and method == "groups" else 0)
    assert len(full) == 65536
    # Direct distance-indexed reference. It shares no lookup tables with
    # the learner and checks distributions beyond four-source layouts.
    for i, prediction in enumerate(full):
        row = format(i, "016b")
        pairs = [(row[t], row[-t]) for t in range(1,4)]
        fires = any(a != b if mode == "xor" else "1" in (a,b) for a,b in pairs)
        assert prediction == str(int(not fires))
    print(mode, "verified all 65,536 relative inputs")


def transfer():
    # Independent optimization task. The same learner can decline to fit.
    layouts = [seed] + ["".join(str(1-int(v)) if k in (i,j) else v for k,v in enumerate(seed))
                        for i,a in enumerate(seed) for j,b in enumerate(seed) if a+b=="10"]
    rows = [x[i:]+x[:i]+label for x in layouts for i,label in enumerate(respond(x))]
    def orbit(x):
        return min(x[i:]+x[:i] for i in range(len(x)))
    known = {orbit(x) for x in layouts}
    shifted = novel = 0
    classes = set()
    for places in combinations(range(len(seed)), 4):
        x = ''.join(str(int(i in places)) for i in range(len(seed)))
        if x in layouts:
            continue
        canonical = orbit(x)
        if canonical in known:
            shifted += 1
        else:
            novel += 1
            classes.add(canonical)
    assert (shifted, novel, len(classes)) == (630, 690, 46)
    result = learn(rows, [])
    assert len(layouts) == 45 and result.endswith("unresolved 201\n")
    print("wells", result.strip().splitlines()[-1], "no forecasts")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    driver = Path(sys.argv[1] if len(sys.argv) > 1 else root/"build/goodboy").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        for name, src in [("discover", root/"examples/filters.boy"), ("groups", root/"examples/groups.boy"),
                          ("pulses", here/"pulses.boy")]:
            run(driver, "build", name, src)
        controls()
        frozen = {mode: freeze(mode) for mode in ("xor", "or")}
        print("layouts", len(train), len(held))
        for mode, (manifest, forecasts, full) in frozen.items():
            print(manifest, end="")
            score(mode, forecasts, full)
        transfer()
