"""Select an experiment before seeing any swap labels, then score every possible choice."""
import sys
import os, subprocess, tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path

here = Path(__file__).resolve().parent
sites = range(16)
def bits(on):
    return "".join("1" if i in on else "0" for i in sites)

launch = set(sites[::4])
base = bits(launch)
swaps = {(i, j): bits(launch ^ {i, j}) for i in sorted(launch) for j in sites if j not in launch}
known = {base, *swaps.values()}
held = [s for c in combinations(sites, 4) if (s := bits(c)) not in known]
assert len(known) == 49 and len(held) == 1771
queries = "".join(s + "\n?\n" for s in held)

def recount(opening, columns, names, plan):
    # Recompute every radius test directly. Get pre/post membership via ? only.
    n = len(columns[0])
    choices = {}
    for c, s in enumerate(columns):
        for src, a in enumerate(s):
            for dst, b in enumerate(s):
                if a + b != "10":
                    continue
                col = list(columns)
                col[c] = "".join(str(1-int(x)) if i in (src,dst) else x for i,x in enumerate(s))
                choices[c,src,dst] = col
    q = "".join("\n".join(cols) + "\n?\n" for cols in [columns, *choices.values()])
    rows = run("./groups", *names, data=opening+q)
    masks = [r.split()[-1] for r in rows if r.startswith("forecast ")]
    assert len(masks) == len(choices)+1
    def test(s,i,r):
        return any(s[(i+k)%n]=="1" for k in range(-r,r+1) if k)
    scores = {}
    for ((c,a,b),cols), after in zip(choices.items(), masks[1:]):
        flips = [sum(test(columns[c],i,r) != test(cols[c],i,r) for r in range(1,n//2+1))
                 if i not in (a,b) and masks[0][i] == after[i] == "1" else 0 for i in range(n)]
        scores[c,a,b] = sum(flips), "".join(str(int(x>0)) for x in flips)
    best = max((s for s,w in scores.values()), default=0)
    top = [k for k,(s,w) in scores.items() if s==best and s>0]
    expected = "no experiment" if not top else "try %d %d %d %d %s" % (*top[0],*scores[top[0]])
    assert plan[-1] == expected, (plan,expected)
    return scores, top

def experiment(mode, counts):
    def simulate(layouts):
        labels = run("./pulses", mode, data="\n".join(layouts)+"\n")
        assert len(layouts) == len(labels)
        for s,y in zip(layouts, labels):
            assert y == bits({i for i in sites for t in (1,2,3)
                              if int(s[i-t])+int(s[(i+t)%16]) in counts})
        return labels
    def fit(train, command="!"):
        rows = run("./groups", "x", data=train + command + "\n" + queries)
        plan = [r for r in rows if not r.startswith("forecast ")]
        forecasts = [r.rsplit(" ",1) for r in rows if r.startswith("forecast ")]
        assert len(forecasts)==len(held) and len({x for x,m in forecasts})==1
        return plan, forecasts[0][0], [int(m,2) for x,m in forecasts]

    opening = base+"\n"+simulate([base])[0]+"\n"
    prior = fit(opening)
    new = fit(opening, command="!!")
    assert prior[1:] == new[1:]
    print(mode, "opening", *prior[0][:-1], sep="\n")
    chosen = {}
    for method, f in [("!",prior), ("!!",new)]:
        print(method, f[0][-1])
        trials = [r for r in f[0] if r.startswith("try ")]
        assert len(trials) <= 1
        if trials:
            _, c, a, b, score, watch = trials[0].split()
            k = int(a),int(b)
            assert c=="0" and k in swaps and "1" in watch and all(watch[i]=="0" for i in k)
            chosen[method] = k,watch
    solo = any(r.startswith("leaders 1 ") for r in prior[0])
    if solo:
        scores, top = recount(opening, [base], ["x"], new[0])
    else:
        assert prior == new
    outcomes = dict(zip(swaps,simulate(list(swaps.values()))))
    fits = {}
    for k,s in swaps.items():
        train = opening+s+"\n"+outcomes[k]+"\n"
        fits[k] = fit(train)

    truth = [int(y,2) for y in simulate(held)]
    silent = len(held)*len(base) - sum(bin(y).count("1") for y in truth)
    def grade(f):
        plan,name,masks = f
        leaders = int(next(r for r in plan if r.startswith("leaders ")).split()[1])
        total = sum(bin(m).count("1") for m in masks)
        errors = sum(bin(m&y).count("1") for m,y in zip(masks,truth))
        return leaders==1 and total>0 and errors==0, leaders,name,total,errors,silent-total+errors
    results = {k:grade(f) for k,f in fits.items()}
    print("held",len(held),"silent",silent,"refutations",sum(any(" first actor " in r for r in f[0]) for f in fits.values()))
    print("prior (pass, leaders, rule, predictions, errors, missed)", grade(prior))
    print("all swaps",Counter(results.values()))
    for method,(k,w) in chosen.items():
        print(method,k,"watched",[(i,outcomes[k][i]) for i in sites if w[i]=="1"],results[k])
    wins = sum(x[0] for x in results.values())
    print("uniform",str(wins)+"/"+str(len(swaps)), "first legal",min(swaps),results[min(swaps)])
    print("failed swaps",[k for k,r in results.items() if not r[0]])
    if solo:
        print("score, success -> count",sorted(Counter((s,results[a,b][0]) for (c,a,b),(s,w) in scores.items()).items()))
        print("top class:",sum(results[a,b][0] for c,a,b in top),"/",len(top),top)
    assert chosen["!!"][0] == ((0,6) if solo else (0,5))
    assert results[chosen["!!"][0]][3:] == (3260, 0, 2124 if solo else 0)
    if mode == "xor":
        assert solo and "!" not in chosen and wins == 40
        assert grade(prior)[3:] == (15600, 10960, 744)
        assert len(top) == 8 and all(results[a,b][0] for c,a,b in top)
    else:
        assert not solo and wins == 48 and chosen["!"] == chosen["!!"]
    assert results[min(swaps)][0]

def boundaries():
    # Odd rings, another attribute, self rules of both polarities and no useful edit.
    for columns, events in [
        (["1100000","0000100"], "0011111"),
        (["0000100","1100000"], "0011111"),
        (["1111000","0100010"], "1111000"),
        (["110"], "001"),
    ]:
        names = ["first","second"][:len(columns)]
        opening = "\n".join([*columns,events,""])
        plan = run("./groups", *names, data=opening+"!!\n")
        assert plan[-2].startswith("leaders 1 ")
        _, top = recount(opening, columns, names, plan)
        if "0000100" in columns:
            assert top[0][0] == columns.index("0000100")
        if len(events)==3:
            assert not top
    assert run("./groups","x",data="11000\n00000\n!!\n")[-2:] == ["leaders 0 support 0","no experiment"]
    print("PASS: direct odd-ring recount, column permutation, both self polarities, no gain, no contrast")

if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    with tempfile.TemporaryDirectory() as tmp:
        def run(*cmd, data=""):
            return subprocess.check_output(cmd, cwd=tmp, input=data, text=True,
                                           env=dict(os.environ, TMPDIR=tmp)).splitlines()
        driver = Path(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy").resolve()
        run(driver, "build", "groups", here.parents[2] / "examples/groups.boy")
        run(driver, "build", "pulses", here / "pulses.boy")
        experiment("xor", (1,))
        experiment("or", (1, 2))
        boundaries()
