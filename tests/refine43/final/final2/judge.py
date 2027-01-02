"""Independent slide-magazine oracle. Run as python3 -B judge.py TOOL [MEMORY]."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DONE = (0, None, ())


def arrangements(n, distance):
    # Start from the physical operation of extracting and inserting a slide.
    # Duplicate adjacent mistakes and the original state collapse naturally.
    out = set()
    for i in range(n):
        for j in range(n):
            if abs(i-j) <= distance:
                reel = list(range(n))
                reel.insert(j, reel.pop(i))
                out.add(tuple(reel))
    return frozenset(out)


def move(row, a):
    n = len(row)
    if a < n-1:
        return None, row[:a] + tuple(sorted(row[a:a+2])) + row[a+2:]
    if a == n-1:
        drops = [i+1 for i in range(n-1) if row[i] > row[i+1]]
        assert len(drops) <= 1
        return ("s" + str(drops[0]) if drops else "clear"), row
    # Read the direction of the largest global displacement. This avoids
    # relying on the local digit test used by the model at the crease.
    shift = [value-i for i, value in enumerate(row)]
    if not any(shift):
        return "clear", row
    if max(shift) == -min(shift):
        return "pair", row
    return ("late" if max(shift) > -min(shift) else "early"), row


def solve(initial, time, allowed):
    # Every node carries the entire visible policy, including the original
    # action number and all possible reply strings. Keep no-op comparisons
    # because they can win the tie when there is slack.
    @lru_cache(None)
    def visit(rows, ticks):
        if rows == {target}:
            return DONE
        if not ticks:
            return None
        best = None
        for a in allowed:
            groups = defaultdict(set)
            for row in rows:
                reply, after = move(row, a)
                groups[reply].add(after)
            branches = []
            for reply, group in sorted(groups.items()):
                child = visit(frozenset(group), ticks-1)
                if child is None:
                    break
                branches.append((reply, child))
            else:
                asks = int(a >= n-1) + max(child[0] for _, child in branches)
                tree = asks, a, tuple(branches)
                if best is None or tree[:2] < best[:2]:
                    best = tree
                if not asks:
                    break
        return best
    n = len(next(iter(initial)))
    target = tuple(range(n))
    policy = visit(initial, time)
    visit.cache_clear()
    return policy


def used(tree):
    if tree == DONE:
        return set()
    return {tree[1]}.union(*(used(child) for _, child in tree[2]))


def transcript(tree, row, deadline, prompts):
    n = len(row)
    answers = output = ""
    elapsed = 0
    while tree != DONE:
        _, a, branches = tree
        reply, row = move(row, a)
        if reply is None:
            output += f"do align-{a+1}\n"
        else:
            output += "ask crease\n" if a == n-1 else "ask slant\n"
            valid = {key for key, _ in branches}
            alphabet = ({"clear"} | {f"s{i}" for i in range(1,n)}
                        if a == n-1 else {"clear", "early", "late", "pair"})
            expected = (output, valid, alphabet)
            assert prompts.setdefault(answers, expected) == expected
            answers += reply + "\n"
        tree = dict(branches)[reply]
        elapsed += 1
    assert elapsed <= deadline and row == tuple(range(n))
    return answers, output + "done\n"


def check(command, answers, code, output):
    p = subprocess.run(command, input=answers, text=True, capture_output=True, timeout=15)
    if (p.returncode, p.stdout) != (code, output):
        raise AssertionError((command, answers, code, output, p.returncode, p.stdout, p.stderr))


def main():
    if not __debug__:
        raise RuntimeError("run without -O")
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: judge.py TOOL [MEMORY]")
    tool = Path(sys.argv[1]).resolve()
    memory = ["--memory", Path(sys.argv[2]).resolve()] if len(sys.argv) == 3 else []
    cases = (HERE / "cases.tsv").read_text(encoding="ascii").splitlines()
    assert len(cases) == len(set(cases)) == 14
    outcomes = Counter()
    starts = prefixes = impossible = deletable = 0
    with tempfile.TemporaryDirectory(prefix="slides-") as folder:
        exe = Path(folder) / "restore"
        subprocess.run([tool, "controller", *memory, exe, HERE / "model.boy"],
                       check=True, timeout=60)
        for line in cases:
            args = line.split("\t")
            n, distance, deadline = map(int, args)
            rows = arrangements(n, distance)
            policy = solve(rows, deadline, range(n+1))
            cmd = [exe, *args]
            if policy is None:
                outcomes["rejected"] += 1
                check(cmd, "", 3, "")
                continue
            outcomes[str(policy[0])] += 1
            keep = sorted(used(policy))
            if len(keep) < n+1:
                assert solve(rows, deadline, keep) == policy
                deletable += 1
            prompts = {}
            worst = 0
            for row in sorted(rows):
                answers, output = transcript(policy, row, deadline, prompts)
                check(cmd, answers, 0, output)
                worst = max(worst, answers.count("\n"))
                starts += 1
            assert worst == policy[0]
            for prefix, (text, valid, alphabet) in prompts.items():
                check(cmd, prefix, 2, text)
                check(cmd, prefix + "invalid\n", 2, text)
                prefixes += 1
                for bad in sorted(alphabet - valid):
                    check(cmd, prefix + bad + "\n", 2, text)
                    impossible += 1
    assert outcomes["0"] and outcomes["rejected"] and prefixes and deletable
    print("slides: worst observations", dict(sorted(outcomes.items())),
          "starts", starts, "EOF/invalid prefixes", prefixes, "impossible answers", impossible,
          "solved with unused actions removed by oracle", deletable)


if __name__ == "__main__":
    main()
