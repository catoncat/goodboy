"""A controlled trial of transferring a learned hypothesis as source code."""
import csv
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "examples"


def experiment(driver, exams, writer):
    def run(*args):
        return subprocess.run([driver, *args], text=True, capture_output=True, timeout=10)

    with TemporaryDirectory() as d:
        library = Path(d) / "ideas.boy"
        # Frozen development programs. Learn a policy before seeing test inputs.
        with library.open("w") as f:
            for name in ("rotations", "fare"):
                r = run("derive", EXAMPLES / (name + ".boy"))
                r.check_returncode()
                f.write(r.stdout.replace("guess learned", "guess " + name))
        writer.writerow(("case", "budget", "memory", "status", "proposals", "imported",
                         "witnesses", "screened", "checks", "origin", "symbols"))
        for program in sorted(exams.glob("*.boy")):
            for limit in (64, 14000):
                for warm in (False, True):
                    opts = ["--ideas=" + str(library)] if warm else []
                    result = run("derive", "--explain", f"--terms={limit}", *opts, program)
                    if result.returncode not in (0, 4):
                        raise RuntimeError((program.name, result.stderr))
                    origin = "none"
                    stats = re.search(r"derive: (\d+) proposals, (\d+) imported, (\d+) witnesses, "
                                      r"(\d+) screened, (\d+) full checks", result.stderr)
                    goal = re.search(r"symbols (\d+); minimal yes", result.stderr)
                    if not stats or not goal or int(stats[1]) > limit:
                        raise RuntimeError(result.stderr)
                    if result.returncode == 0:
                        # Parse and validate the learned declaration from scratch.
                        exported = Path(d) / "proposal.boy"
                        exported.write_text(result.stdout)
                        origin = result.stdout.split()[1].split("(")[0]
                        check = run("check", "--explain", "--ideas=" + str(exported),
                                    "--using=" + origin, "--limit=" + goal[1], program)
                        if check.returncode:
                            raise RuntimeError(check.stderr)
                    writer.writerow((program.stem,limit,int(warm),result.returncode,*stats.groups(),
                                     origin,goal[1]))


if __name__ == "__main__":
    root = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "fresh"
    if not list(root.glob("*.boy")):
        sys.exit("No input programs")
    experiment(Path(sys.argv[1]).resolve(),root,csv.writer(sys.stdout,lineterminator="\n"))
