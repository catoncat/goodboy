"""Independent time bounds and black-box replay for the slide magazine."""
import os
import signal
import subprocess
import sys
import tempfile
from collections import deque
from functools import lru_cache
from itertools import product
from pathlib import Path

ORDERS = tuple("".join(s) for s in product("HV", repeat=6) if s.count("V") == 3)
ALL = (1 << len(ORDERS)) - 1
PORTRAITS = tuple(
    sum(1 << i for i, order in enumerate(ORDERS) if order[p] == "V")
    for p in range(6)
)


@lru_cache(None)
def ticks(lo, hi, possible, vertical, reads):
    """Least worst time for original slots [lo, hi) with at most 'reads' queries."""
    if lo == hi:
        return 0
    best = 4 * (hi - lo)
    for slot, start, end in ((lo, lo + 1, hi), (hi - 1, lo, hi - 1)):
        # Automatic removal never reveals which original orders survived.
        best = min(best, 4 + ticks(start, end, possible, vertical, reads))
        v = possible & PORTRAITS[slot]
        h = possible ^ v
        if not (h and v):
            # Rotations commute with reads and automatic scans. Postpone
            # them until the next fixed scan, then turn at most once.
            cost = 1 + 2 * (vertical != bool(v))
            best = min(best, cost + ticks(start, end, possible, bool(v), reads))
        elif reads:
            # Only a genuinely uncertain end can make a read useful.
            worst = max(ticks(lo, hi, part, vertical, reads - 1) for part in (h, v))
            best = min(best, 1 + worst)
    return best


def timed_out(signum, frame):
    raise TimeoutError("no timely response from compiled program")


def replay(exe, order, limit):
    """The child gets no arguments. Only a requested mark crosses the pipe."""
    tray = deque(order)
    jig = "H"
    elapsed = 0
    answers = []
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="ascii") as child:
        signal.alarm(5)
        try:
            while True:
                line = child.stdout.readline()
                if line == "done\n":
                    assert not tray, f"premature done with {tray} remaining"
                    child.stdin.close()
                    assert child.wait(timeout=2) == 0
                    assert child.stdout.read() == "", "output after done"
                    return elapsed, answers
                assert tray, f"expected done, got {line!r}"
                if line == "do rotate\n":
                    jig = "H" if jig == "V" else "V"
                    elapsed += 2
                else:
                    left = line.endswith("-left\n")
                    end = "left" if left else "right"
                    if line == f"ask read-{end}\n":
                        elapsed += 1
                        mark = tray[0 if left else -1]
                        answers.append(mark)
                        child.stdin.write(mark + "\n")
                        child.stdin.flush()
                    elif line == f"do fixed-{end}\n":
                        mark = tray.popleft() if left else tray.pop()
                        assert mark == jig, f"fed {mark} into {jig} fixture"
                        elapsed += 1
                    elif line == f"do auto-{end}\n":
                        if left:
                            tray.popleft()
                        else:
                            tray.pop()
                        elapsed += 4
                    else:
                        raise AssertionError(f"invalid command or early EOF: {line!r}")
                assert elapsed <= limit, f"over time at {elapsed}"
        except Exception as err:
            raise AssertionError(f"{limit} ticks, {order}, answers {answers}: {err}") from err
        finally:
            signal.alarm(0)
            if child.poll() is None:
                child.kill()


def check_bad_input(exe, answers):
    # Abort at the final question after a valid prefix, not just on the first read.
    prefix = "".join(mark + "\n" for mark in answers[:-1])
    for last in ("", "unknown\n"):
        result = subprocess.run([exe], text=True, input=prefix + last,
                                stdout=subprocess.PIPE, timeout=5)
        lines = result.stdout.splitlines()
        assert result.returncode == 2 and "done" not in lines, (last, result)
        assert lines[-1].startswith("ask ") and sum(
            line.startswith("ask ") for line in lines) == len(answers)


def check(tool, work, limit, bounds):
    source = Path(__file__).with_name("slides.boy")
    program = work / f"slides-{limit}.boy"
    exe = program.with_suffix("")
    optimum = next((q for q, t in enumerate(bounds) if t <= limit), None)
    proc = subprocess.run([tool, "plan", program, source, "--", str(limit)], timeout=60)
    if optimum is None:
        assert proc.returncode == 3 and not os.path.lexists(program), proc
        print(f"{limit} ticks: exit 3, no output file", flush=True)
        return
    proc.check_returncode()
    subprocess.run([tool, "release", exe, program], check=True, timeout=60)
    runs = [replay(exe, order, limit) for order in ORDERS]
    longest = max((a for _, a in runs), key=len)
    assert len(longest) == optimum, (limit, optimum, longest)
    if longest:
        check_bad_input(exe, longest)
    histories = {tuple(a) for _, a in runs}
    print(f"{limit} ticks: {len(runs)} orders passed, worst {len(longest)} reads, "
          f"max time {max(t for t, _ in runs)}, {len(histories)} answer histories",
          flush=True)


def main(tool):
    signal.signal(signal.SIGALRM, timed_out)
    assert len(ORDERS) == 20
    # Five different reads determine the sixth orientation by conservation.
    bounds = [ticks(0, 6, ALL, False, q) for q in range(6)]
    known = max(ticks(0, 6, 1 << i, False, 0) for i in range(len(ORDERS)))
    print(f"minimum deadlines at 0..5 reads: {bounds}, known order: {known}", flush=True)
    assert bounds == [24, 24, 22, 22, 20, 17] and known == 12
    ticks.cache_clear()
    for limit in range(16, 25):
        with tempfile.TemporaryDirectory(prefix=".slides-", dir=os.getcwd()) as tmp:
            os.environ["TMPDIR"] = tmp
            check(tool, Path(tmp), limit, bounds)


if __name__ == "__main__":
    main(sys.argv[1])
