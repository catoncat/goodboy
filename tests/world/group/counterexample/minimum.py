"""Run from the repository root with python3 -B path/to/minimum.py build/goodboy."""
from collections import Counter
from itertools import combinations, islice
import os
from pathlib import Path
import subprocess
import sys
import tempfile

GROUP = Path.cwd() / "tests/world/group"
EX = Path.cwd() / "examples"
sys.path.insert(0, str(GROUP))
from channels import gb, rows, run
from delivery_questions import compare, readouts
from delivery_witness import play

N = 40
SEEDS = {"A": {15: 4, 19: 3}, "B": {15: 5, 19: 2}, "C": {16: 13, 19: 2}}
# Pairs give (rotations contradicted, unshifted first day) for settle and advance.
EXPECTED = {
    ("A", 180): ((16, 18), (0, 0)), ("A", 4096): ((16, 18), (0, 0)),
    ("B", 180): ((33, 34), (33, 34)), ("B", 4096): ((32, 34), (32, 34)),
    ("C", 180): ((32, 29), (37, 28)), ("C", 4096): ((36, 19), (37, 21)),
}
TRACE = ["2 15 Order 19 0 0", "9 19 Deliver 15 1 0", "14 15 Order 19 1 0",
         "17 19 Deliver 15 2 0", "18 19 Learn 19 0 1"]


def small():
    for size in range(3):
        yield from combinations(range(6*N), size)


def opening(columns):
    x = [0]*N
    for c in columns:
        x[c % N] |= 1 << (c // N)
    return x


def forecast(tmp, learner, probes, cases):
    assert [(int(s.split()[0]), set(s.split()[1:40])) for s in probes] == [
        (m, {"0"}) for m in (0, 1, 2, 4, 8, 16, 32, 63)]
    train = list(rows(probes))
    assert len(train) == 320
    # Query each distinct relative feature row once. Rollouts get all 40 views.
    with tempfile.TemporaryFile(mode="w+", dir=tmp) as f:
        print(len(train), *train, sep="\n", file=f)
        for cols in small():
            q = bytearray(b"0" * (6*N))
            for c in cols:
                q[c] = ord("1")
            print(q.decode(), file=f)
        for masks in cases:
            dummy = " ".join(map(str, masks)) + " " + "0"*N
            for q in rows([dummy]):
                print(q[:-1], file=f)
        f.seek(0)
        *log, mark, answers = subprocess.check_output([learner], stdin=f, text=True).splitlines()
    tests = (41, 42, 43, 44, 76, 77, 78, 79)
    assert mark == "frozen" and log == [f"test {c} {c} mask 1 gain 2" for c in tests], log
    assert len(answers) == 28921 + N*len(cases) and set(answers) == {"0", "1"}
    print("8 probes, 320 rows, frozen unary columns", *tests, "mask 1 gain 2 each")
    return dict(zip(small(), answers[:28921])), answers[28921:]


def possible_workers(x):
    """Relax the rules. Allow unlimited grain and cash once sourced, and free regular edges."""
    fields = {i for i, m in enumerate(x) if m & 2}
    targets = fields.copy()
    if any(m & 1 for m in x) and (fields or any(m & 8 for m in x)):
        targets.update(i for i, m in enumerate(x) if m & 4)
    return {(j+d) % N for j in targets for d in range(-4, 5) if d}


def census(tmp, predictions):
    # Independently check absolute native barriers, including credit at row zero.
    exes = list(readouts(tmp, gb))
    todo, counts, claims = small(), Counter(), Counter()
    while batch := list(islice(todo, 64)):
        cases = [opening(cols) for cols in batch]
        base, union = compare(exes, cases)
        for cols, x, a, b in zip(batch, cases, base, union):
            allowed = possible_workers(x)
            counts[len(cols)] += 1
            for i in range(N):
                view = tuple(sorted(c//N*N + (c-i) % N for c in cols))
                excluded = predictions[view] == "1"
                assert not (excluded and i in allowed), (cols, i, "possible work")
                assert excluded == (b[i] == "0"), (cols, i, "Union barrier")
                assert a[i] == b[i], (cols, i, "paired control")
                claims[len(cols)] += excluded
    assert list(counts.values()) == [1, 240, 28680]
    assert list(claims.values()) == [40, 9280, 1071840]
    print("switches / openings / actor queries / exclusions / possible exceptions")
    for n in counts:
        print(n, counts[n], N*counts[n], claims[n], 0)


def rotations(seed):
    for k in range(N):
        yield [seed.get((i-k) % N, 0) for i in range(N)]


def sweep(exe, tracer, limit, name, cases, forecasts):
    for policy in ("settle", "advance"):
        days, clips = [], []
        for k, masks in enumerate(cases):
            actor = (19+k) % N
            pred = forecasts[k*N:(k+1)*N]
            flags, first, cost, _ = play(exe, masks, policy)
            assert pred[actor] == flags[actor] == "1"
            assert {i for i in range(N) if pred[i] == flags[i] == "1"} == {actor}
            assert all(not d or i in possible_workers(masks) for i, d in enumerate(first))
            assert not cost or limit == 180
            days.append(first[actor])
            clips.append(cost)
            if k == 0:
                print(name, limit, policy, "unshifted skills",
                      [(i, d) for i, d in enumerate(first) if d], "clips", cost)
                if name in ("A", "B") and first[actor]:
                    check, again, cost2, path = play(tracer, masks, policy)
                    assert (check, again, cost2) == (flags, first, cost)
                    prefix = [e for e in path if int(e.split()[0]) <= first[actor]]
                    if name == "A":
                        assert prefix == TRACE
                    else:
                        deliveries = [int(e.split()[0]) for e in prefix if " Deliver " in e]
                        assert deliveries == ([27, 31] if policy == "settle" else [9, 33])
                        assert prefix[-1] == "34 19 Learn 19 0 1"
                    print("  commits through first Learn:", " / ".join(prefix))
        reached = [k for k, d in enumerate(days) if d]
        print("  hits", len(reached), "of 40, clips", sum(clips), "days by shift", *days)
        assert (len(reached), days[0]) == EXPECTED[name, limit][policy == "advance"]
        if name == "A" and policy == "settle":
            assert reached == [0, 1, 4, 5, 8, 9, 12, 13, 16, 25, 28, 29, 32, 33, 36, 37]
            assert Counter(days) == ({0: 24, 18: 8, 26: 8} if limit == 180 else {0: 24, 18: 16})


def main(tmp):
    def build(name, *files):
        subprocess.run([gb, "release", tmp/name, *files], cwd=tmp, check=True)
        return tmp/name

    world = EX/"delta_union.boy"
    probe = run(build("probe", world, GROUP/"channels.boy"))
    cases = [x for seed in SEEDS.values() for x in rotations(seed)]
    for name, seed in SEEDS.items():
        print(name, "nonzero masks", seed)
    small_answers, answers = forecast(tmp, build("learner", EX/"filters.boy"), probe, cases)
    census(tmp, small_answers)
    # Change only the optional trace output. Read the state at each committed revision.
    src = (GROUP/"delivery_play.boy").read_text()
    before, marker, after = src.partition("if trace {")
    assert marker and after.count("25u") == 4 and after.count("26u") == 1
    src = before.replace('arg(0u) == "trace"', 'true') + marker + after.replace(
        "26u", "15u").replace("25u", "19u")
    driver = tmp/"trace.boy"
    driver.write_text(src.replace("world_now(w,shifts(19u))", "world_at(w,r,shifts(19u))")
                         .replace("world_now(w,skill(19u))", "world_at(w,r,skill(19u))"))
    wide = tmp/"wide.boy"
    source = world.read_text()
    assert source.count("limit 180u") == 1
    wide.write_text(source.replace("limit 180u", "limit 4096u"))
    assert run(build("wide-probe", wide, GROUP/"channels.boy")) == probe
    for limit, rules in [(180, world), (4096, wide)]:
        exe = build("play", rules, GROUP/"delivery_play.boy")
        tracer = build("trace", rules, driver)
        for j, name in enumerate(SEEDS):
            sweep(exe, tracer, limit, name, cases[j*N:(j+1)*N], answers[j*N*N:(j+1)*N*N])


if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    with tempfile.TemporaryDirectory() as d:
        os.environ.update(TMPDIR=d, CLANG_MODULE_CACHE_PATH=str(Path(d)/"modules"))
        main(Path(d))
