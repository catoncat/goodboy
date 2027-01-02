"""Check every question, including the order seen after each reply."""
import itertools as it
import os
from pathlib import Path
import signal
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
MAX = 2**32 - 1
DEFAULT = "-"


def check(p, width, masks, ranks):
    # Bit q is the immutable truth of column q. Find the answer before play.
    n = len(masks)
    goal = next((i for i, x in enumerate(masks) if x == (1 << width) - 1), n)
    seen, failed = set(), set()
    order = list(range(width)) if n else []
    row = pos = shifts = 0
    p.stdin.write(f"{n}\n{width}\n")
    while True:
        p.stdin.flush()
        line = p.stdout.readline().strip()
        context = (width, masks, ranks, len(seen), line)
        limit, r, at, known, won, q, *perm = map(int, line.split())
        assert (limit, r, at) == (n, row, pos), context
        assert perm == order and sorted(perm) == list(range(width if n else 0)), context
        assert known == len(failed) <= min(r, width) and set(perm[:known]) == failed, context
        if r == n or at == width:
            assert q == -1 and r == goal and won == int(goal < n), context
            assert len(seen) <= n * width, context
            return len(seen), shifts, known
        assert won == 0 and 0 <= r < n and 0 <= at < width, context
        assert 0 <= q < width and q == perm[at] and (r, q) not in seen, context
        seen.add((r, q))
        ok = (masks[r] >> q) & 1
        rank = ranks[r]
        p.stdin.write(f"{ok}\n{rank}\n")
        if ok:
            pos += 1
        else:
            # Stable insertion into the previous prefix, never moving right.
            dest = min(at, len(failed), MAX if rank == DEFAULT else rank)
            order.remove(q)
            order.insert(dest, q)
            shifts += at - dest
            failed.add(q)
            row, pos = row + 1, 0


def suite(p):
    cases = queries = 0
    for n, w in it.product(range(4), repeat=2):
        # Before row i at most i distinct witnesses can exist.
        plans = list(it.product(*(range(min(i + 1, w or 1)) for i in range(n))))
        if n and w:
            plans += [(DEFAULT,) * n, (MAX,) * n]
        for masks in it.product(range(1 << w), repeat=n):
            for plan in plans:
                queries += check(p, w, masks, plan)[0]
                cases += 1
    print(f"Small tables: {cases} runs, {queries} questions, {cases + queries} states")
    # Reject the current last test on every row under front insertion.
    cycle = tuple(255 ^ (1 << (7 - i % 8)) for i in range(16))
    for rank, expected in [(0, (128, 112, 8)), (DEFAULT, (100, 28, 8))]:
        counts = check(p, 8, cycle, (rank,) * 16)
        assert counts == expected, counts
        print(f"Rotating failures, rank {rank}: {counts} (questions, displaced slots, witnesses)")
    # Cross a word boundary, repeat failures, then stop before another valid row.
    full = (1 << 33) - 1
    masks = tuple(full ^ (1 << q) for q in (32, 31, 17, 31, 32, 0)) + (full, full)
    counts = check(p, 33, masks, (DEFAULT, MAX, 1, 0, MAX, 2, 0, DEFAULT))
    assert counts[2] == 4
    print(f"Mixed ranks, 33 columns: {counts}, first survivor 6")


def controls():
    def run(name, *args, data=""):
        return sp.run(["./" + name, *args], input=data, text=True, capture_output=True, timeout=3)

    for args in ((), ("isolated",)):
        p = run("fork", *args)
        assert (p.returncode, p.stdout, p.stderr) == (0, "exhausted\n", ""), p
    for data in ("0\n3\n", "1\n0\n", "1\n1\n1\n-\n", "1\n1\n0\n-\n"):
        for op in ("pass", "reject"):
            p = run("probe", op, data=data)
            assert p.returncode == 2 and "screen already finished" in p.stderr, p
        p = run("probe", "ask", data=data)
        assert p.returncode == 2 and "screen already finished" in p.stderr, p
    print("Aliases and snapshots agree. All 12 terminal operations rejected.")
    p = run("probe", data=f"{MAX}\n0\n{MAX}\n1\n1\n-\n")
    assert p.returncode == 0 and p.stdout.splitlines() == [
        f"{MAX} 0 0 0 1 -1", f"{MAX} 0 0 0 0 0 0", f"{MAX} 0 1 0 1 -1 0"], p
    print("Maximum row limit: zero and one test, both survive at row 0")


def timeout(*_):
    raise TimeoutError("No complete dialogue within 15 seconds")


def main():
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    root = HERE.parents[2]
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        os.environ.update(TMPDIR=tmp, CLANG_MODULE_CACHE_PATH=tmp, XDG_CACHE_HOME=tmp)
        for name in ("probe", "fork"):
            sp.run([root / "build/goodboy", "build", name, HERE / (name + ".boy")], check=True, timeout=15)
        signal.signal(signal.SIGALRM, timeout)
        with sp.Popen(["./probe"], text=True, stdin=sp.PIPE, stdout=sp.PIPE) as p:
            try:
                signal.alarm(15)
                suite(p)
                p.stdin.close()
                assert p.stdout.read() == "" and p.wait() == 0
            finally:
                signal.alarm(0)
                if p.poll() is None:
                    p.kill()
        controls()
        os.chdir(HERE)


if __name__ == "__main__":
    main()
