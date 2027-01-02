"""Report cost separately from algebraic size. No timing thresholds."""
from pathlib import Path
from statistics import median
from subprocess import PIPE, run
from tempfile import TemporaryDirectory
from time import perf_counter
import sys

root = Path(__file__).resolve().parents[2]
driver = Path(sys.argv[1]).resolve()
suite = root / "tests/discovery/compass"
sources = [suite / f"{s}.boy" for s in ("compass", "longsouth")]
words = ["HQS" * 512, "SQ" * 768, "S" * 1536, "QHS" * 512]


def timed(*args):
    t = perf_counter()
    output = run(args, check=True, stdout=PIPE, timeout=15).stdout
    return (perf_counter() - t) * 1000, output


with TemporaryDirectory() as work:
    folder = Path(work)
    for src, dest in (sources, sources[::-1]):
        learn, text = timed(driver, "derive", src)
        memory = folder / "previous.boy"
        memory.write_bytes(text)
        prior = f"--prior={memory}"
        options = [(), (prior,), (prior, f"--ideas={root / 'stdlib/methods/reconsider.boy'}")]
        times = [[[], [], []] for _ in options]
        binaries = [folder / str(i) for i in range(len(options))]
        for i, opts in enumerate(options):
            times[i][1].append(timed(driver, "build", binaries[i], *opts, dest)[0])
        answer = None
        for turn in range(6):
            for i in [(turn + j) % 3 for j in range(3)]:
                times[i][0].append(timed(driver, "check", *options[i], dest)[0])
                elapsed, result = timed(binaries[i], *words)
                if answer is not None and answer != result:
                    sys.exit("native programs disagree")
                answer = result
                times[i][2].append(elapsed)
        print(src.name, "to", dest.name, f"derive {learn:.2f} ms")
        print("method      check_ms   build_ms   four_words_ms")
        for binary, name, results in zip(binaries, ("empty", "all", "vary"), times):
            print(f"{name:8}", *(f"{median(r):10.2f}" for r in results))
            binary.unlink()
