#!/usr/bin/env python3
"""Paired release benchmark for Goodboy first. Python 3.9+, standard library."""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
MODES = {"default": [], "source": ["--discovery=source"]}
MASK = (1 << 32) - 1
PAIRS = 6


def saving_months(target, tier):
    # Invert the triangular number using integer arithmetic.
    need = (100 * target + tier) // (tier + 1)
    return (math.isqrt(8 * need - 1) + 1) // 2 if need else 0


# Dimensions, small-order dimensions, independent oracle, outside success/failure.
CASES = {
    "shipping": ((2048,), (32,), lambda u: (u + 15) // 16, (2048,), (2049,)),
    "transit": ((256, 8), (8, 8), lambda t, p: t + (p - t) % 8, (262, 6), (263, 7)),
    "savings": ((128, 16), (3, 16), saving_months, (128, 0), (129, 0)),
}


def manual_loop(text):
    """Only for exercising the harness with the pre-first snapshot."""
    text, matches = re.subn(
        r"discover fn ([^\n]+?) over \([^)]*\) \{\s*first (\w+) in (\d+u) \{ ([^{}]+) \}",
        r'fn \1 {\n    each \2 in \3 { if \4 { return \2; } }\n'
        r'    panic("no solution");\n    return 0u;', text)
    if matches != 1:
        raise ValueError("expected one first declaration")
    return text


def encode(rows):
    return (" ".join(str(x) for row in rows for x in row) + "\n").encode()


def digest(answers, passes):
    # A rotation by one changes the weighted sum by n * old_first - sum.
    # This oracle costs O(n + passes), independent of the measured loop.
    n, total = len(answers), sum(answers)
    weights = [sum(i * a for i, a in enumerate(answers, 1))]
    for a in answers[:-1]:
        weights.append(weights[-1] + n * a - total)
    checksum = start = 0
    for p in range(passes):
        checksum = (checksum + weights[start]) & MASK
        start = ((checksum + p + 1) & MASK) % n
    return f"{checksum}\n".encode()


def order(index):
    return ("source", "default") if index % 2 else ("default", "source")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", type=Path, help="absolute path to goodboy")
    parser.add_argument("out", type=Path, help="new directory; never reused")
    parser.add_argument("--manual", action="store_true", help="each-loop A/A smoke test only")
    args = parser.parse_args()
    gb = args.goodboy
    if not gb.is_absolute() or not gb.is_file() or not os.access(gb, os.X_OK):
        parser.error("goodboy must be an absolute executable path")
    out = args.out.absolute()
    if out.exists() or out.is_symlink():
        parser.error("output directory must be new")
    out.mkdir(parents=True)
    env = dict(os.environ, TMPDIR=str(out), OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    if hasattr(os, "getpriority"):
        os.nice(max(0, 15 - os.getpriority(os.PRIO_PROCESS, 0)))
    kind = "MANUAL each A/A (no first optimization)" if args.manual else "first release"
    report = dict(kind=kind, goodboy=str(gb), system=platform.system(),
                  machine=platform.machine(), python=platform.python_version(),
                  clock="perf_counter_ns", cases={}, status="incomplete")
    print(kind, flush=True)

    def save():
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")

    def run(cmd, data=b"", expected=b"", reject=False):
        t = time.perf_counter_ns()
        proc = subprocess.run(cmd, input=data, capture_output=True, env=env, cwd=out, timeout=20)
        ns = time.perf_counter_ns() - t
        if reject:
            ok = proc.returncode > 0 and proc.stderr and not proc.stdout
        else:
            ok = proc.returncode == 0 and (expected is None or proc.stdout == expected)
        if not ok:
            (out / "failed.stdin").write_bytes(data)
            (out / "failed.stdout").write_bytes(proc.stdout)
            (out / "failed.stderr").write_bytes(proc.stderr)
            if expected is not None:
                (out / "failed.expected").write_bytes(expected)
            save()
            raise RuntimeError(f"{cmd} exited {proc.returncode}, unexpected result; see {out}/failed.*")
        return ns, proc

    save()
    for index, (name, (dims, small, oracle, outside, bad)) in enumerate(CASES.items()):
        src = out / (name + ".boy")
        text = (HERE / src.name).read_text()
        src.write_text(manual_loop(text) if args.manual else text)
        bins = {m: out / f"{name}.{m}" for m in MODES}
        case = dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(), builds=[], workloads={})
        report["cases"][name] = case
        # Diagnostics stay out of timed builds. Keep refusals to specialize.
        for m in order(index):
            _, proc = run([gb, "check", "--explain", *MODES[m], src], expected=None)
            (out / f"{name}.{m}.explain").write_bytes(proc.stderr + proc.stdout)
        for pair in range(2):
            for m in order(index + pair):
                ns, _ = run([gb, "release", bins[m], *MODES[m], src], expected=None)
                case["builds"].append(dict(mode=m, ns=ns, bytes=bins[m].stat().st_size))
        compile_ms = {m: statistics.median(b["ns"] for b in case["builds"]
                                           if b["mode"] == m) / 1e6 for m in MODES}
        case["compile_ms"] = compile_ms
        case["default_minus_source_bytes"] = bins["default"].stat().st_size - bins["source"].stat().st_size
        print(f"{name} release default/source {compile_ms['default']:.2f}/{compile_ms['source']:.2f} ms"
              f"  {bins['default'].stat().st_size}/{bins['source'].stat().st_size} bytes", flush=True)

        rows = list(itertools.product(*(range(d) for d in dims)))
        random.Random(7100 + index).shuffle(rows)
        check = rows + [outside]
        exact = "".join(f"{oracle(*r)}\n" for r in check).encode()
        for m in order(index):
            run([bins[m], str(len(check)), "0"], encode(check), exact)
            _, proc = run([bins[m], "1", "1"], encode([bad]), reject=True)
            (out / f"{name}.{m}.no-solution").write_bytes(proc.stderr)
        case["checked"] = dict(domain=len(rows), outside_ok=outside, outside_error=bad)

        rng = random.Random(8100 + index)
        early = [tuple(rng.randrange(d) for d in small) for _ in rows]
        for label, batch, passes in (("full", rows, 384), ("early", early, 192)):
            data = encode(batch)
            (out / f"{name}.{label}.in").write_bytes(data)
            expected = digest([oracle(*r) for r in batch], passes)
            samples = []
            result = dict(records=len(batch), passes=passes, calls=len(batch) * passes,
                          checksum=int(expected), samples=samples)
            case["workloads"][label] = result
            for pair in range(-1, PAIRS):  # one untimed warm-up pair, then AB BA ...
                times = {}
                for m in order(index + pair):
                    ns, _ = run([bins[m], str(len(batch)), str(passes)], data, expected)
                    times[m] = ns
                if pair >= 0:
                    samples.append(times)
            ratios = [s["source"] / s["default"] for s in samples]
            ms = {m: statistics.median(s[m] for s in samples) / 1e6 for m in MODES}
            result.update(median_ms=ms, paired_speedup=statistics.median(ratios),
                          ratio_range=[min(ratios), max(ratios)], default_wins=sum(v > 1 for v in ratios))
            print(f"  {label:5} default/source {ms['default']:.2f}/{ms['source']:.2f} ms"
                  f"  paired {statistics.median(ratios):.3f}x [{min(ratios):.3f}, {max(ratios):.3f}]"
                  f"  default wins {result['default_wins']}/{PAIRS}", flush=True)
            save()

    if not args.manual:
        # Both modes must reject at x=3. Keep the actual diagnostic for inspection.
        for tag, bound, pred in [("unsat", 3, "k >= x"),
                                 ("trap", 4, "k == x || 10u / (3u - x) == 0u")]:
            src = out / f"{tag}.boy"
            src.write_text("discover fn probe(x: u32) -> u32 over (4u) {\n"
                           f"    first k in {bound}u {{ {pred} }}\n}}\nfn main() {{}}\n")
            for m, flags in MODES.items():
                _, proc = run([gb, "check", *flags, src], reject=True)
                (out / f"{tag}.{m}.stderr").write_bytes(proc.stderr)
    report["status"] = "passed"
    save()


if __name__ == "__main__":
    main()
