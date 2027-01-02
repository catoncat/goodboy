"""Ablate Goodboy VM dispatch and spilling. All variants execute each instruction."""
import argparse
from pathlib import Path
import random
import resource
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIGHTER = ROOT / "fighters/goodboy"


def explicit(source):
    """Expose one uninterrupted chain of opcode comparisons to the backend."""
    start = source.index("        if op <= 1u {")
    end = source.index("        if op == 2u", start)
    push = source[source.index("            stack[sp]", start):source.index("            if op == 0u", start)]
    return (source[:start] + "        if op == 0u {\n" + push +
            "            top = slots[arg];\n            continue;\n        } else if op == 1u {\n" +
            push + "            top = arg;\n            continue;\n        } else " + source[end:].lstrip())


def shallow(source):
    """Only spill or refill a value that is live below the top two registers."""
    source = source.replace("Every push spills the second register, including the initial padding.",
                            "Only spill a third live stack entry.")
    for statement in ("stack[sp] = below;", "top = stack[sp];", "below = stack[sp];"):
        if source.count(statement) != 1:
            raise ValueError("VM stack source changed")
        source = source.replace(statement, "if sp >= 2u { " + statement + " }")
    return source


def child_cpu():
    t = resource.getrusage(resource.RUSAGE_CHILDREN)
    return t.ru_utime + t.ru_stime


def benchmark(folder, cc, candidate, laps):
    rng = random.Random(72526971)
    for source, count in (("jobs", 50000), ("changes", 37001)):
        for name, path in (("current", FIGHTER), (candidate, folder)):
            subprocess.run([cc, "release", folder/name, path/source/"vm.boy"], check=True, timeout=40)
        ratios = []
        for lap in range(laps + 1):
            batch = "".join(f"vm {rng.getrandbits(32)} {count}\n" for _ in range(6)).encode()
            expected, times = None, {}
            for name in ("current", candidate)[::1 if lap % 2 else -1]:
                start = child_cpu()
                out = subprocess.check_output([folder/name], input=batch, timeout=20)
                times[name] = child_cpu() - start
                if expected is None:
                    expected = out
                if out != expected:
                    raise ValueError((candidate, source, "answers disagree"))
            if lap:
                ratios.append(times["current"] / times[candidate])
        print(candidate, source, count, "paired median speedup", round(statistics.median(ratios), 3),
              "wins", sum(r > 1 for r in ratios), "of", laps, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("compiler", nargs="?", type=Path, default=ROOT/"build/goodboy")
    p.add_argument("--candidate", choices=("explicit", "shallow", "both"), default="both")
    p.add_argument("--laps", type=int, default=7)
    args = p.parse_args()
    cc = args.compiler.resolve()
    for transform in (explicit, shallow):
        name = transform.__name__
        if args.candidate not in ("both", name):
            continue
        with tempfile.TemporaryDirectory(prefix="vm4-") as tmp:
            folder = Path(tmp)
            for subdir in ("jobs", "changes"):
                (folder/subdir).mkdir()
                src = (FIGHTER/subdir/"vm.boy").read_text()
                (folder/subdir/"vm.boy").write_text(transform(src))
            subprocess.run([sys.executable, "-B", ROOT/"tests/vm3.py", "--fighter", folder,
                            "--compiler", cc], check=True, timeout=90)
            if args.laps:
                benchmark(folder, cc, name, args.laps)


if __name__ == "__main__":
    main()
