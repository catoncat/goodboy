"""Black-box checks for source, learned source, and the two native executables."""
import csv
import io
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import transfer

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "examples"
DRIVER = Path(sys.argv[1]).resolve()


def run(*args, data="", status=0):
    proc = subprocess.run(args, input=data, text=True, capture_output=True, timeout=25)
    if proc.returncode != status:
        raise AssertionError((args, proc.returncode, proc.stdout, proc.stderr))
    return proc


def finite(tmp):
    shifts = EXAMPLES / "rotations.boy"
    fare = EXAMPLES / "fare.boy"
    for name, symbols in [("--identity", 12), ("--using=cycle", 3), ("--limit=2", 2)]:
        log = run(DRIVER, "check", name, "--explain", shifts).stderr
        assert f"symbols {symbols};" in log
        assert "conflict 3 histories at (offset=0)" in log
    run(DRIVER, "check", "--using=odd", shifts, status=3)
    run(DRIVER, "check", "--limit=1", shifts, status=3)
    run(DRIVER, "check", "--limit=2", "--budget=0", shifts, status=4)
    run(DRIVER, "derive", "--terms=0", shifts, status=4)

    idea = tmp / "new.boy"
    for source, expected in [(shifts, 2), (fare, 4)]:
        with_witness = run(DRIVER, "derive", "--explain", source)
        all_terms = run(DRIVER, "derive", "--explain", "--no-feedback", source)
        assert with_witness.stdout == all_terms.stdout
        costs = [int(re.search(r"(\d+) full checks", r.stderr)[1])
                 for r in (with_witness, all_terms)]
        assert costs[0] < costs[1]
        print(source.name, "full checks without/with feedback", *reversed(costs))
        idea.write_text(with_witness.stdout)
        run(DRIVER, "check", f"--ideas={idea}", "--using=learned",
            f"--limit={expected}", source)
    idea.write_text("accept 1\n")
    run(DRIVER, "check", f"--ideas={idea}", shifts, status=2)

    # Two genuine address spaces. Neither gets the other half of the input.
    left, right = tmp / "send", tmp / "receive"
    run(DRIVER, "build", left, "--sender", shifts)
    run(DRIVER, "build", right, "--receiver", shifts)
    before = left.read_bytes()
    run(DRIVER, "build", left, "--limit=1", fare, status=3)
    assert left.read_bytes() == before
    codes = list(map(int, run(left, data="".join(f"{i}\n" for i in range(12))).stdout.split()))
    assert len(codes) == 12 and set(codes) == {0, 1}
    rows = [(i, j) for i in range(12) for j in range(3)]
    days = run(right, data="".join(f"{codes[i]} {j}\n" for i, j in rows)).stdout.split()
    assert len(days) == len(rows)
    for (i, j), day in zip(rows, map(int, days)):
        assert day in range(3) and day != (i+j) % 3
    for bad in ["2 1\n", "-1 0", "0 0 1", "0 1\0", "0 999999999999999999999"]:
        run(right, data=bad, status=2)

    case = tmp / "trap.boy"
    base = "early x in 0..3\nanswer z in 0..2\n"
    # Allowed sets {0,1}, {1,2}, {0}, {2}. The first merge costs a symbol.
    case.write_text(base + "accept (x == 0 && z < 2) || (x == 1 && z > 0) || "
                    "(x == 2 && z == 0) || (x == 3 && z == 2)\n")
    assert "symbols 3;" in run(DRIVER, "check", "--greedy", "--explain", case).stderr
    assert "symbols 2; minimal yes" in run(DRIVER, "check", "--explain", case).stderr
    case.write_text(base + "accept 1\nguess learned = x\n")
    idea.write_text(run(DRIVER, "derive", case).stdout)
    run(DRIVER, "check", f"--ideas={idea}", "--using=learned2", case)
    for cmd in ("derive", "emit"):
        with case.open("rb") as readonly:
            assert subprocess.run([DRIVER, cmd, case], stdout=readonly, timeout=5).returncode != 0
    for body, status in [("accept 9223372036854775807 + x", 2), ("accept 1 / x", 2),
                         ("given 0\naccept 1", 2), ("accept 0", 3),
                         ("accept x == 0 || 10 / x", 0), ("accept 1\nguess leak = z", 2)]:
        case.write_text(base + body + "\n")
        run(DRIVER, "check", case, status=status)


def authored(tmp):
    for suite in ("authored", "fresh", "harbor"):
        inputs = HERE / suite
        for problem in sorted(inputs.glob("*.boy")):
            log = run(DRIVER, "build", tmp / problem.stem, "--explain", problem).stderr
            assert "minimal yes" in log, log
        print(run(sys.executable, "-B", inputs / "judge.py", tmp).stdout, end="")
        buf = io.StringIO()
        transfer.experiment(DRIVER, inputs, csv.writer(buf, lineterminator="\n"))
        assert buf.getvalue() == (inputs / "transfer.csv").read_text(), suite


with TemporaryDirectory() as directory:
    finite(Path(directory))
    authored(Path(directory))
