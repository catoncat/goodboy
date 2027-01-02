"""Independent moving-target oracle. Usage: judge.py TOOL [MEMORY] [--plans]."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
COMMANDS = ("do coast", "do divert", "do transfer", "ask sector", "ask service")


class Routes:
    def __init__(self, stops, second, rest, deadline):
        self.starts = tuple(product(range(stops), (1, 2)))
        self.full = (1 << len(self.starts)) - 1
        self.limit = deadline
        self.rest = rest
        self.stops = stops
        self.gates = (0, second)
        # Work entirely in initial trajectory coordinates. A recovered cart
        # no longer requires coverage. It cannot block a command, and any
        # further observation from it is an immediately terminal parked reply.
        self.at_gate = []
        self.east = []
        self.local = sum(1 << i for i, (_, stride) in enumerate(self.starts) if stride == 1)
        for t in range(deadline):
            locations = [(start + stride*t) % stops for start, stride in self.starts]
            self.at_gate.append(tuple(sum(1 << i for i, p in enumerate(locations) if p == gate)
                                      for gate in self.gates))
            self.east.append(sum(1 << i for i, p in enumerate(locations) if p < (stops+1)//2))

    def moves(self, remaining, t, gate, hot):
        if t >= self.limit:
            return
        yield 0, t+1, gate, False, {None: remaining}
        if not hot:
            yield 1, t+1, gate, self.rest, {None: remaining & ~self.at_gate[t][gate]}
        yield 2, t+1, 1-gate, False, {None: remaining}
        yield 3, t+1, gate, False, {"east": remaining & self.east[t],
                                    "west": remaining & ~self.east[t]}
        if t+2 <= self.limit:
            yield 4, t+2, gate, False, {"local": remaining & self.local,
                                        "express": remaining & ~self.local}

    @lru_cache(None)
    def first(self, remaining, t, gate, hot, quota):
        """First command meeting a hard query quota, or -1 if none can."""
        if not remaining:
            return len(COMMANDS)
        for a, later, dest, wait, groups in self.moves(remaining, t, gate, hot):
            spare = quota - int(a >= 3)
            if spare >= 0 and all(self.first(ids, later, dest, wait, spare) != -1
                                  for ids in groups.values()):
                return a
        return -1

    def minimum(self, remaining, t, gate, hot):
        for q in range(self.limit - t + 1):
            a = self.first(remaining, t, gate, hot, q)
            if a != -1:
                return q, a
        return None, None

    def replay(self, start, prompts):
        # Replay one physical trolley, including unreported early capture.
        # Recompute the local minimum at each answer rather than spending
        # an unused allowance inherited from a more difficult sibling.
        t = gate = 0
        hot = parked = False
        remaining = self.full
        position, speed = self.starts[start]
        sent = expected = ""
        while remaining:
            assert parked or remaining & (1 << start)
            _, a = self.minimum(remaining, t, gate, hot)
            assert a is not None
            move = next(x for x in self.moves(remaining, t, gate, hot) if x[0] == a)
            _, later, dest, wait, groups = move
            expected += COMMANDS[a] + "\n"
            if a == 1:
                assert not hot
                parked |= position == self.gates[gate]
            if a >= 3:
                if parked:
                    reply = "parked"
                elif a == 3:
                    reply = "east" if 2*position < self.stops else "west"
                else:
                    reply = "express" if speed == 2 else "local"
                command, replies = prompts.setdefault(sent, (expected, set()))
                assert command == expected
                replies.add(reply)
                sent += reply + "\n"
                remaining = 0 if parked else groups[reply]
            else:
                remaining = groups[None]
            if not parked:
                position = (position + speed*(later-t)) % self.stops
            t, gate, hot = later, dest, wait
        assert parked and t <= self.limit
        return sent, expected + "done\n"


def check(cmd, answers, status, transcript):
    p = subprocess.run(cmd, input=answers, text=True, capture_output=True, timeout=15)
    if (p.returncode, p.stdout) != (status, transcript):
        raise AssertionError((cmd, answers, status, transcript, p.returncode, p.stdout, p.stderr))


def standalone(tool, options, directory, index, args, optimum):
    source = directory / f"plan{index}.boy"
    exe = directory / f"run{index}"
    command = [tool, "plan", *options, source, HERE / "model.boy", "--", *args]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if optimum is None:
        assert proc.returncode == 3 and not (source.exists() or source.is_symlink()), (
            args, proc.returncode, proc.stdout, proc.stderr)
        return None
    assert proc.returncode == 0, (args, proc.returncode, proc.stdout, proc.stderr)
    header = source.read_text(encoding="utf-8").splitlines()[0]
    assert header == f"// Goodboy plan. Worst observations {optimum}, deadline {args[3]}.", header
    subprocess.run([tool, "release", exe, source], check=True, timeout=60)
    return [exe]


def main():
    if not __debug__:
        raise RuntimeError("run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    parser.add_argument("memory", type=Path, nargs="?")
    parser.add_argument("--plans", action="store_true", help="also compile and replay standalone plans")
    flags = parser.parse_args()
    tool = flags.tool.resolve()
    options = ["--memory", flags.memory.resolve()] if flags.memory else []
    cases = (HERE / "cases.tsv").read_text(encoding="ascii").splitlines()
    assert len(cases) == len(set(cases)) == 20
    counts, starts, prefixes, impossible_replies = Counter(), 0, 0, 0
    with tempfile.TemporaryDirectory(prefix="gb-trolley-") as tmp:
        exe = Path(tmp) / "recover"
        subprocess.run([tool, "controller", *options, exe, HERE / "model.boy"],
                       check=True, timeout=60)
        for index, line in enumerate(cases):
            args = line.split("\t")
            cmd = [exe, *args]
            routes = Routes(*map(int, args))
            optimum, _ = routes.minimum(routes.full, 0, 0, False)
            counts[str(optimum)] += 1
            commands = [cmd]
            if flags.plans:
                plan = standalone(tool, options, Path(tmp), index, args, optimum)
                if plan is not None:
                    commands.append(plan)
            if optimum is None:
                check(cmd, "", 3, "")
            else:
                prompts, worst = {}, 0
                for i in range(len(routes.starts)):
                    sent, transcript = routes.replay(i, prompts)
                    for run in commands:
                        check(run, sent, 0, transcript)
                    starts += 1
                    worst = max(worst, sent.count("\n"))
                assert worst == optimum, (line, optimum, worst)
                for prefix, (text, allowed) in prompts.items():
                    for run in commands:
                        check(run, prefix, 2, text)
                        check(run, prefix + "unexpected\n", 2, text)
                        if "parked" not in allowed:
                            check(run, prefix + "parked\n", 2, text)
                    prefixes += 1
                    if "parked" not in allowed:
                        impossible_replies += 1
            routes.first.cache_clear()
    print("controller + standalone" if flags.plans else "controller",
          "trolley: worst observations", dict(sorted(counts.items())), "starts", starts,
          "bad/EOF prefixes", prefixes, "impossible parked replies", impossible_replies)


if __name__ == "__main__":
    main()
