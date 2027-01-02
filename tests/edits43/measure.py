"""From the source root: python3 tests/edits43/measure.py [build/goodboy]."""
import argparse
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

DRIVER = Path(__file__).with_suffix(".boy").read_text()
MODES = ("auto", "tree", "batch", "hand")
SEED = 314159265
MASK = (1 << 32) - 1


def source(case, mode):
    # Keep the trace and checksum identical. Only change the four watch operations.
    watch = "watch score = fees with edits;"
    if case == "pages":
        # Reuse the independent author's unmodified function. Only the I/O
        # driver changes so the timing need not count thousands of prints.
        rules = (Path(__file__).parent / "independent/3/transcription.boy").read_text()
        main = DRIVER[DRIVER.index("fn step("):]
        main = main.replace(watch, "watch score = longest_manual with edits;")
        main = main.replace(", x;", ", x % 101u;")
        return rules[:rules.index("fn main(")] + main
    if mode != "hand":
        return DRIVER.replace(watch, f"watch score = {case} with edits;")
    init = "let xs = new u32[n]; var used = 0u; var score = 0u;"
    push = "xs[used] = x; used = used + 1u;"
    pop = "used = used - 1u; let last = xs[used];"
    patch = "let delta = x - xs[pos]; xs[pos] = x;"
    if case == "fees":
        # The changed item contributes delta times all other weights,
        # plus delta for every later item. No division by two modulo 2^32.
        init += " var total = 0u;"
        push += " score = score + total * (x + 1u); total = total + x;"
        pop += " total = total - last; score = score - total * (last + 1u);"
        patch = ("let change = total - xs[pos] + used - pos - 1u; " + patch +
                 " score = score + delta * change; total = total + delta;")
    else:
        push += " score = score + x;"
        pop += " score = score - last;"
        patch += " score = score + delta;"
    return (DRIVER.replace(watch, init).replace("append score, x;", push)
            .replace("replace score, pos, x;", patch).replace("undo score;", pop))


def reference(case, n, cycles, x):
    # Recompute from scratch, independent of both incremental implementations.
    def observe(check):
        if case == "fees":
            total = value = 0
            for item in xs:
                value += total * (item + 1)
                total += item
        elif case == "pages":
            value = run = 0
            for item in xs:
                if item >= 80:
                    run = 0
                elif item:
                    run += 1
                    if run > value:
                        value = run
        else:
            value = sum(xs)
        return ((check ^ value) * 16777619) & MASK

    def step(x):
        return (x * 1664525 + 1013904223) & MASK

    xs = []
    event = (lambda v: v % 101) if case == "pages" else (lambda v: v)
    check = 0
    for _ in range(n):
        x = step(x)
        xs.append(event(x))
        check = observe(check)
    for _ in range(cycles):
        x = step(x)
        pos = (x >> 8) % n
        x = step(x)
        xs[pos] = event(x)
        check = observe(check)
        xs.pop()
        check = observe(check)
        x = step(x)
        xs.append(event(x))
        check = observe(check)
    return str(check)


def timed(command):
    start = time.perf_counter_ns()
    output = subprocess.check_output(command, text=True)
    return time.perf_counter_ns() - start, output.strip()


def measure(args, tmp, case):
    modes = ("auto", "batch") if case == "pages" else MODES
    binaries = {}
    build = {}
    samples = {mode: [] for mode in modes}
    trace = (args.width, args.cycles, SEED)
    expected = reference(case, *trace)
    for mode in modes:
        exe = binaries[mode] = tmp / (case + "-" + mode)
        src = exe.with_suffix(".boy")
        src.write_text(source(case, mode))
        flags = ["--history=" + mode] if mode in ("batch", "tree") else []
        build[mode], _ = timed([args.goodboy, "release", exe, *flags, src])
    # Report the first launch separately. Rotate the order for the warm runs.
    for run in range(args.rounds + 1):
        offset = run % len(modes)
        for mode in modes[offset:] + modes[:offset]:
            elapsed, output = timed([binaries[mode], *map(str, trace)])
            if output != expected:
                raise SystemExit(f"{case}/{mode}: got {output!r}, expected {expected}")
            samples[mode].append(elapsed)
    edits = args.width + 3 * args.cycles
    for mode in modes:
        first, *warm = samples[mode]
        ns = statistics.median(warm)
        print(f"{case} {mode} {edits} {expected} {build[mode]/1e6:.3f} "
              f"{binaries[mode].stat().st_size} {first/1e6:.3f} {ns/1e6:.3f} {ns/edits:.2f}",
              ",".join(map(str, warm)))


def positive(value):
    n = int(value)
    if not 0 < n <= MASK:
        raise argparse.ArgumentTypeError("expected a positive u32")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", nargs="?", default="build/goodboy")
    parser.add_argument("--width", type=positive, default=64)
    parser.add_argument("--cycles", type=positive, default=100000)
    parser.add_argument("--rounds", type=positive, default=3, help="warm runs after the first launch")
    parser.add_argument("--case", choices=("fees", "weight", "pages"))
    args = parser.parse_args()
    print(f"# width={args.width} cycles={args.cycles} seed={SEED} rounds={args.rounds}")
    print("case mode edits checksum build_ms exe_bytes first_ms median_ms ns_per_edit warm_ns")
    with tempfile.TemporaryDirectory() as directory:
        for case in ([args.case] if args.case else ("fees", "weight")):
            measure(args, Path(directory), case)


if __name__ == "__main__":
    main()
