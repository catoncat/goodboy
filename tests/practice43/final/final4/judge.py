"""Independent raw-history oracle. Usage: judge.py [goodboy [memory]]."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
QUEUES = tuple(sorted(set(permutations((2, 2, 3, 3, 5)))))
START = tuple(range(len(QUEUES)))
assert len(START) == 30


class Oracle:
    def __init__(self, left, right, change):
        self.stock = (left, right)
        self.change = change

    @lru_cache(None)
    def stock_left(self, path, world, side):
        spent = sum(size for size, chosen in zip(QUEUES[world], path) if chosen == side)
        return self.stock[side] - spent

    @lru_cache(None)
    def choices(self, path, possible):
        # Keep original queue identities even after two histories coalesce.
        # The only public physical history is the list of feed selections.
        pos = len(path)
        active = path[-1] if path else 0
        choices = []
        for name, cost in [("ticket", 1), ("pair-total", 2), ("gauge", 1)]:
            if name == "pair-total" and pos == 4:
                continue
            groups = defaultdict(list)
            for wid in possible:
                queue = QUEUES[wid]
                if name == "ticket":
                    answer = queue[pos]
                elif name == "pair-total":
                    answer = sum(queue[pos:pos+2])
                else:
                    answer = self.stock_left(path, wid, active)
                groups[str(answer)].append(wid)
            # A constant reply cannot help: it costs time and one query and
            # leaves both the machine state and the candidate set unchanged.
            if len(groups) > 1:
                choices.append(("ask " + name, cost, path,
                                {ans: tuple(ids) for ans, ids in groups.items()}))
        for side, name in enumerate(("left", "right")):
            if all(self.stock_left(path, wid, side) >= QUEUES[wid][pos] for wid in possible):
                cost = 1 + (active != side) * self.change
                choices.append(("do " + name, cost, path + (side,), {None: possible}))
        return choices

    @lru_cache(None)
    def duration(self, path, possible, quota):
        """Minimum guaranteed duration under an independent hard query quota."""
        if len(path) == 5:
            return 0
        best = float("inf")
        for _, cost, new_path, groups in self.choices(path, possible):
            left = quota - int(None not in groups)
            if left >= 0:
                worst = max(self.duration(new_path, ids, left) for ids in groups.values())
                best = min(best, cost + worst)
        return best

    def minimum(self, path, possible, budget):
        # One tick per remaining cut is unavoidable. Additional time bounds
        # the number of queries even if all feed changes were free.
        return next((q for q in range(budget - (5 - len(path)) + 1)
                     if self.duration(path, possible, q) <= budget), None)

    def first(self, path, possible, budget):
        # Enumerated in the declared action order, so the first feasible
        # choice at the exact optimum checks lower-numbered ties too.
        q = self.minimum(path, possible, budget)
        assert q is not None
        for name, cost, new_path, groups in self.choices(path, possible):
            left = q - int(None not in groups)
            if left >= 0 and all(self.duration(new_path, ids, left) <= budget - cost
                                 for ids in groups.values()):
                return name, cost, new_path, groups
        raise AssertionError((path, possible, budget))

    def trace(self, wid, budget, prompts):
        possible, path = START, ()
        sent = expected = ""
        while len(path) < 5:
            name, cost, path, groups = self.first(path, possible, budget)
            expected += name + "\n"
            budget -= cost
            assert budget >= 0
            answer, possible = next((ans, group) for ans, group in groups.items() if wid in group)
            if answer is not None:
                assert prompts.setdefault(sent, expected) == expected
                sent += answer + "\n"
        assert all(self.stock_left(path, wid, side) >= 0 for side in (0, 1))
        return sent, expected + "done\n"


def compare(cmd, inputs, code, output):
    p = subprocess.run(cmd, input=inputs, text=True, capture_output=True, timeout=15)
    if (p.returncode, p.stdout) != (code, output):
        raise AssertionError((cmd, inputs, code, output, p.returncode, p.stdout, p.stderr))


def main():
    if len(sys.argv) > 3:
        raise SystemExit("judge.py [goodboy [memory]]")
    gb = Path(sys.argv[1] if len(sys.argv) > 1 else "build/goodboy").resolve()
    memory = ["--memory", Path(sys.argv[2]).resolve()] if len(sys.argv) == 3 else []
    cases = (HERE / "cases.tsv").read_text(encoding="ascii").splitlines()
    assert len(set(cases)) == len(cases) == 27
    counts = Counter()
    runs = prefixes = plan_runs = plan_rejections = 0
    with tempfile.TemporaryDirectory(prefix="gb-web-cutter-") as tmp:
        ctl = Path(tmp) / "machine"
        subprocess.run([gb, "controller", *memory, ctl, HERE / "model.boy"],
                       check=True, timeout=60)
        for row in cases:
            args = row.split("\t")
            left, right, deadline, change = map(int, args)
            judge = Oracle(left, right, change)
            optimum = judge.minimum((), START, deadline)
            counts[str(optimum)] += 1
            cmd = [ctl, *args]
            # Sample the source-emitting path too. The resulting executable
            # receives neither the model, the memory nor any command arguments.
            app = None
            if memory and (left, right, deadline, change) in {
                    (7, 8, 11, 1), (7, 8, 12, 1), (8, 11, 7, 2)}:
                source = Path(tmp) / f"result-{deadline}.boy"
                compare([gb, "plan", *memory, source, HERE / "model.boy", "--", *args],
                        "", 3 if optimum is None else 0, "")
                assert source.exists() == (optimum is not None)
                if optimum is None:
                    plan_rejections += 1
                else:
                    app = source.with_suffix("")
                    subprocess.run([gb, "release", app, source], check=True, timeout=60)
            if optimum is None:
                compare(cmd, "", 3, "")
            else:
                worst, prompts = 0, {}
                for wid in START:
                    sent, expected = judge.trace(wid, deadline, prompts)
                    compare(cmd, sent, 0, expected)
                    if app:
                        compare([app], sent, 0, expected)
                        plan_runs += 1
                    worst = max(worst, sent.count("\n"))
                    runs += 1
                assert worst == optimum, (row, worst, optimum)
                for prefix, output in prompts.items():
                    compare(cmd, prefix, 2, output)
                    compare(cmd, prefix + "invalid\n", 2, output)
                    if app:
                        compare([app], prefix, 2, output)
                        compare([app], prefix + "invalid\n", 2, output)
                prefixes += len(prompts)
            for f in (judge.duration, judge.choices, judge.stock_left):
                f.cache_clear()
    assert (runs, counts["None"]) == (540, 9)
    print("web cutter: worst queries", dict(sorted(counts.items())),
          "replays", runs, "EOF and invalid-answer prefixes", prefixes)
    if memory:
        assert (plan_runs, plan_rejections) == (60, 1)
        print("independent plan replays", plan_runs, "rejections without output", plan_rejections)


if __name__ == "__main__":
    main()
