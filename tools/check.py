"""Exercise real compiled programs. Pass numbers.json for all official large inputs."""
import json
import sys
import subprocess
import tempfile
from pathlib import Path

fighter = Path("fighters/goodboy")
jobs = sorted((fighter / "jobs").glob("*.boy"))
tests = sorted((fighter / "tests").glob("*.boy"))


def run(cmd, ok=True, data=None):
    p = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=30)
    if (p.returncode == 0) != ok:
        raise SystemExit(f"unexpected exit {p.returncode}: {cmd}\n{p.stdout[-500:]}{p.stderr[-1000:]}")
    return p


def verify(binary, lines):
    requests, expected = zip(*(line.rsplit(" ", 1) for line in lines))
    output = run([binary], data="".join(q + "\n" for q in requests)).stdout.splitlines()
    for q, a, got in zip(requests, expected, output, strict=True):
        if got != a and not (q.startswith("nbody ") and len(got) == 8 and abs(int(a, 16) - int(got, 16)) <= 1):
            raise SystemExit(f"{q} wanted {a}, got {got}")
    print(f"{binary}: {len(requests)} matched")


def check_negatives():
    with tempfile.TemporaryDirectory() as tmp:
        for f in tests:
            q, want = f.read_text().splitlines()[0].rsplit(" ", 1)
            bad = Path(tmp) / f.name
            bad.write_text(f"{q} {hex(int(want, 16) ^ 1)}\n")
            p = run(["build/arena", "--test", bad], ok=False)
            if "expected" not in p.stderr:
                raise SystemExit(f"wrong failure: {p.stderr}")
        out = Path(tmp) / "bad"
        for kind in ("types", "memory"):
            bad = fighter / "broken" / kind / "sieve.boy"
            src = [bad if path.name == bad.name else path for path in jobs]
            run(["build/goodboy", "build", out, *src], ok=kind == "memory")
            if kind == "memory":
                err = run([out], data="sieve 1 1000\n", ok=False).stderr
                if "index out of bounds" not in err:
                    raise SystemExit(err)
    print("24 wrong expectations, type error and out-of-bounds read rejected")


if __name__ == "__main__":
    verify("build/arena", Path("tests/tiny.txt").read_text().splitlines())
    verify("build/changed", Path("tests/changes.txt").read_text().splitlines())
    check_negatives()
    if len(sys.argv) > 1:
        timing = json.loads(Path(sys.argv[1]).read_text())["answers"]
        sizes = Path("tests/sizes.txt").read_text().splitlines()
        full = [f"{job} {2774813107 + i*7919} {size} {ans}"
                for line in sizes for job, size in [line.split(" ", 1)]
                for i, ans in zip(range(24), timing[job], strict=True)]
        if len(full) != 480:
            raise SystemExit("expected 20 timed jobs")
        verify("build/arena", full)
