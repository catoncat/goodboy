"""Run from this directory with python3 -B endurance.py /path/to/build/goodboy."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

N = 1000
# Sum (cell + 1) * value over the journal. A probe writes a constant.
# Both running totals contribute a triangular sum over completed cycles.
labels = [2, 1] * (N // 2)
observed = labels[1:] + labels[:1]
probe = sum((2*N+i+1)*y for i, y in enumerate(observed))
delta = sum((3*N+i+1)*y for i, y in enumerate(observed))
delta += sum((4*N+i+1)*{1: 3, 2: 7}[y] for i, y in enumerate(labels))


def expected(months):
    if months == "full":
        cycles, remainder = divmod(35000 - 2*N, 3*N)
        assert remainder == 0
        head = 1 + 3*N*cycles
        fields = ["full", head, N, 0, N, head + 1 + N]
        extra = probe
    else:
        cycles = 10 * months
        head = 1 + 3*N*cycles + months
        fields = ["windows", months, head, N*cycles, (32 if months == 1 else 35)*N, 2*N]
        extra = 0
    fields.append(cycles*probe + cycles*(cycles+1)//2*delta + extra)
    return " ".join(map(str, fields))


def timeout(*_):
    raise TimeoutError("native trial exceeded 45 seconds")


def trial(binary, case):
    args = [] if case == 6 else [str(case)]
    start = time.monotonic()
    with subprocess.Popen([binary, *args], stdout=subprocess.PIPE) as child:
        signal.alarm(45)
        try:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
        except BaseException:
            child.kill()
            raise
        finally:
            signal.alarm(0)
        elapsed = time.monotonic() - start
        output = child.stdout.read().decode().strip()
    rss = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    want = expected(case)
    if child.returncode or output != want:
        raise SystemExit(f"case {case} expected {want!r}, got {output!r}, exit {child.returncode}")
    if elapsed >= 45 or rss >= 120_000_000:
        raise SystemExit(f"case {case} exceeded budget with {rss} bytes in {elapsed} s")
    print(f"PASS {output}   {elapsed:.4f} s   {rss} bytes peak RSS", flush=True)


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, timeout)
    driver = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GOODBOY", "goodboy")
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch).resolve()
        binary = root / "endurance"
        env = dict(os.environ, TMPDIR=str(root), CLANG_MODULE_CACHE_PATH=str(root / "modules"))
        subprocess.run([driver, "release", binary, "--explain", "endurance.boy"],
                       check=True, timeout=45, env=env)
        for case in [1, 6, 60, "full"]:
            trial(binary, case)
