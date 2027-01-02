"""Independent matching oracle. Run from the repository root with [goodboy [memory]]."""
from functools import lru_cache
from itertools import combinations, permutations
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
CASTS = tuple(frozenset(("A", *pair)) for pair in combinations("BCDEF", 2))
ALL = frozenset("ABCDEF")
PAIRS = tuple(l + r for l in "ABC" for r in "DEF")


def ready(pair, cast):
    return len(cast.intersection(pair)) == 1


class Judge:
    def __init__(self, trial, mirror, stage):
        self.trial, self.mirror = trial, mirror
        self.monitors = PAIRS if stage == "open" else PAIRS[:3]

    def probes(self, free, casts):
        for pair in self.monitors:
            if not free.issuperset(pair):
                continue
            yes = tuple(c for c in casts if ready(pair, c))
            no = tuple(c for c in casts if not ready(pair, c))
            if yes and no:
                yield pair, yes, no

    @lru_cache(None)
    def duration(self, free, casts, limit):
        # Performances reveal nothing and only remove dancers. Move trials
        # before them, then price every complete matching of the two sides.
        left = sorted(free.intersection("ABC"))
        right = sorted(free.intersection("DEF"))
        best = min(sum(1 if all(ready(pair, c) for c in casts) else self.mirror
                       for pair in zip(left, order)) for order in permutations(right))
        if limit:
            for _, yes, no in self.probes(free, casts):
                cost = max(self.duration(free, group, limit - 1) for group in (yes, no))
                best = min(best, self.trial + cost)
        return best

    def minimum(self, free, casts, beats):
        # Every informative trial strictly reduces the possible cast count.
        return next((q for q in range(len(casts))
                     if self.duration(free, casts, q) <= beats), None)

    def first(self, free, casts, beats):
        # Ask which single action can still attain the optimum. Restore the
        # specified action numbering for ties, including after each reply.
        q = self.minimum(free, casts, beats)
        assert q is not None
        if q:
            for pair, yes, no in self.probes(free, casts):
                if all(self.duration(free, g, q - 1) <= beats - self.trial
                       for g in (yes, no)):
                    return "try", pair, self.trial
        for action, cost in (("duet", 1), ("mirror", self.mirror)):
            for pair in PAIRS:
                if not free.issuperset(pair):
                    continue
                if action == "duet" and not all(ready(pair, c) for c in casts):
                    continue
                if self.duration(free.difference(pair), casts, q) <= beats - cost:
                    return action, pair, cost
        raise AssertionError((free, casts, beats, q))

    def transcript(self, cast, beats, prompts):
        free, casts = ALL, CASTS
        sent = expected = ""
        while free:
            action, pair, cost = self.first(free, casts, beats)
            assert free.issuperset(pair) and cost <= beats and cast in casts
            beats -= cost
            if action == "try":
                assert pair in self.monitors
                expected += f"ask try-{pair}\n"
                assert prompts.setdefault(sent, expected) == expected
                ok = ready(pair, cast)
                sent += "ready\n" if ok else "clash\n"
                casts = tuple(c for c in casts if ready(pair, c) == ok)
            else:
                assert action == "mirror" or ready(pair, cast)
                expected += f"do {action}-{pair}\n"
                free = free.difference(pair)
        return sent, expected + "done\n"


def compare(cmd, inputs, code, output):
    p = subprocess.run(cmd, input=inputs, capture_output=True, text=True, timeout=15)
    if (p.returncode, p.stdout) != (code, output):
        raise AssertionError((cmd, inputs, code, output, p.returncode, p.stdout, p.stderr))


def verify(cmd, judge, beats, optimum):
    prompts = {}
    worst = 0
    for cast in CASTS:
        sent, expected = judge.transcript(cast, beats, prompts)
        # Each cast gets a fresh process. It receives only public answers.
        compare(cmd, sent, 0, expected)
        worst = max(worst, sent.count("\n"))
    assert worst == optimum, (cmd, worst, optimum)
    for prefix, output in prompts.items():
        compare(cmd, prefix, 2, output)
        compare(cmd, prefix + "unexpected\n", 2, output)
    return len(prompts)


def main():
    if len(sys.argv) > 3:
        raise SystemExit("judge.py [goodboy [memory]]")
    gb = Path(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy").resolve()
    memory = Path(sys.argv[2] if len(sys.argv) > 2 else
                  "evidence/practice43/revised/course.mem").resolve()
    cases = (HERE / "cases.tsv").read_text(encoding="ascii").splitlines()
    assert len(cases) == len(set(cases)) == 38
    failed = passed = prompts = products = 0
    with tempfile.TemporaryDirectory(prefix="gb-duets-") as tmp:
        ctl, src = Path(tmp) / "live", HERE / "model.boy"
        subprocess.run([gb, "controller", "--memory", memory, ctl, src],
                       check=True, timeout=60)
        for idx, row in enumerate(cases):
            args = row.split("\t")
            d, t, r = map(int, args[:3])
            oracle = Judge(t, r, args[3])
            optimum = oracle.minimum(ALL, CASTS, d)
            if optimum is None:
                compare([ctl, *args], "", 3, "")
                failed += 1
            else:
                prompts += verify([ctl, *args], oracle, d, optimum)
                passed += len(CASTS)
            # Also test source emission for a rejection and both stage layouts.
            if idx == 0 or (d, t, r) == (13, 1, 5):
                plan, app = Path(tmp) / f"p{idx}.boy", Path(tmp) / f"p{idx}"
                compare([gb, "plan", "--memory", memory, plan, src, "--", *args],
                        "", 3 if optimum is None else 0, "")
                assert plan.exists() == (optimum is not None)
                if optimum is not None:
                    subprocess.run([gb, "release", app, plan], check=True, timeout=60)
                    verify([app], oracle, d, optimum)
                    products += len(CASTS)
            oracle.duration.cache_clear()
    assert (passed, failed, products) == (210, 17, 20)
    print(f"duets: 38 cases, {passed} controller starts, {failed} impossible, "
          f"{prompts} prefixes checked for EOF and invalid answers, {products} plan starts")


if __name__ == "__main__":
    main()
