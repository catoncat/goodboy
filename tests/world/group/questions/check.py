"""Replay the frozen paired questions and compare the complete original rows."""
import argparse
from collections import namedtuple
import csv
from hashlib import sha256
from importlib import import_module
import io
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FIRST = ("sea", "wind")
HELD = ("hill", "kite")
POLICIES = ("fair", "dose", "alpha", "beta", "loom", "echo")
BUDGET = 64
Row = namedtuple("Row", "family case seed strategy signal questions found edits input left right")

# SHA-256 of each original CSV, including the header, empty fields and final LF.
INITIAL = "a28630cb89e36c665fd455a8b9bdc86d66089046f8e45a2ae5c18e467538c950"
RUNS = (
    "bc6c944299db236c7e512084928b0bd3ba6189b1d4b41519bf79f97b707b68ee",
    "f5f43805fdb99f3721109bb88b560486ad229756a3c866ef50c3465c3d5d35cb",
    "18ebf2d8dc695d7f3565017a3a446abfbbc0adfc532aaa6d598e3c7756316fa7",
    "63ad4406a2cb6a6153c6c4d3b3f66ea2f42c1dc222d056abb5b1b787356f4bbb",
)
# Header and the 14 hill case 3 rows taken from all0.csv.
SAMPLE = "5470090c73733912b836798290efd7de1b950aa85304a702cae69700c9f16243"


def check_sources():
    required = {"plan.md", "next.md"}
    required.update(f"{p}.boy" for p in POLICIES if p != "fair")
    required.update(f"{name}.py" for name in FIRST + HELD)
    for line in (HERE / "sources.sha256").read_text().splitlines():
        if line.startswith("#"):
            continue
        digest, name = line.split()
        required.remove(name)
        if sha256((HERE / name).read_bytes()).hexdigest() != digest:
            sys.exit(f"Source mismatch in {name}")
    if required:
        sys.exit(f"Missing source checksums for {sorted(required)}")


def bits(word, width):
    assert len(word) == width and not word.strip("01"), (word, width)
    return word


def trial(exe, n, d, probe, seed, strategy, signal):
    cmd = [exe, str(n), str(d), str(BUDGET), str(seed)]
    if strategy == "dose":
        cmd.append("vary")
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, bufsize=1) as proc:
        try:
            for count in range(1, BUDGET + 1):
                assert select.select([proc.stdout], [], [], 2)[0], "no flushed question"
                x = bits(proc.stdout.readline().removesuffix("\n"), n * d)
                left, right = probe(x)
                found = bits(left, n) != bits(right, n)
                reply = left if signal == "real" else signal * n
                print("!" if found else reply, file=proc.stdin, flush=True)
                if found:
                    break
            assert proc.wait(timeout=2) == 0, "policy failed"
            assert not proc.stdout.read(), "continued after stop"
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if found:
        return count, 1, x.count("1"), x, left, right
    return count, 0, "", "", "", ""


def replay(exes, families, offset, cases=range(13)):
    rows = []
    for name in families:
        family = import_module(name)
        for case in cases:
            n, d, probe, witness = family.make(case)
            assert 8 <= n <= 48 and 2 <= d <= 8
            if case:
                a, b = probe(bits(witness, n * d))
                assert bits(a, n) != bits(b, n), (name, case, "invalid witness")
            else:
                assert witness is None
            seed = case * 31291 + 53 + offset
            for policy in POLICIES:
                signals = ("real",) if policy in ("fair", "dose") else ("real", "0", "1")
                for signal in signals:
                    key = (name, case, seed, policy, signal)
                    try:
                        result = trial(exes[policy], n, d, probe, seed, policy, signal)
                        row = Row(*key, *result)
                        if row.found:
                            # Rebuild the pair before accepting a proposed witness.
                            _, _, repeat, _ = family.make(case)
                            assert case and repeat(row.input) == (row.left, row.right)
                    except Exception as error:
                        raise RuntimeError(f"Trial failed {key}") from error
                    rows.append(row)
    return rows


def verify(name, rows, expected, output):
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(Row._fields)
    writer.writerows(rows)
    data = table.getvalue().encode("ascii")
    if output:
        (output / name).write_bytes(data)
    actual = sha256(data).hexdigest()
    if actual != expected:
        sys.exit(f"{name} mismatch, expected {expected}, got {actual}")
    print(f"Verified {name} ({len(rows)} trials)", flush=True)


def report(title, rows):
    print(f"\n{title}")
    print("policy  reply   pairs   @8  @32  @64  cost32  edits32")
    for policy, signal in dict.fromkeys((r.strategy, r.signal) for r in rows):
        group = [r for r in rows if r.case and (r.strategy, r.signal) == (policy, signal)]
        wins = [r for r in group if r.found]
        a, b, c = (sum(r.questions <= k for r in wins) for k in (8, 32, 64))
        cost = sum(min(32, r.questions) for r in group)
        edits = sum(r.edits for r in wins if r.questions <= 32)
        print(f"{policy:7} {signal:5} {len(group):7} {a:4} {b:4} {c:4} {cost:7} {edits:8}")
    print(flush=True)


def check(exes, sample, output):
    if sample:
        rows = replay(exes, ("hill",), 0, (3,))
        verify("sample.csv", rows, SAMPLE, output)
        report("Sample only, hill case 3", rows)
        return

    for rep, digest in enumerate(RUNS):
        offset = rep * 235711
        early = replay(exes, FIRST, offset)
        if rep == 0:
            # The first table is an exact projection of the later base run.
            initial = [r for r in early if r.strategy != "echo"]
            verify("results1.csv", initial, INITIAL, output)
            report("First freeze, sea and wind", initial)
        held = replay(exes, HELD, offset)
        verify(f"all{rep}.csv", early + held, digest, output)
        if rep == 0:
            report("Transfer, hill and kite", held)
            report("Development for echo, sea and wind", [r for r in early if r.strategy == "echo"])
        else:
            report(f"Seed sensitivity +{offset}, hill and kite", held)
            report(f"Seed sensitivity +{offset}, sea and wind", early)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="only hill case 3 at the base seed")
    parser.add_argument("--csv", type=Path, metavar="DIR", help="save replay tables in a new directory")
    args = parser.parse_args()
    if sys.version_info < (3, 11) or not __debug__:
        sys.exit("Use Python 3.11 or later with assertions enabled")
    check_sources()
    root = Path(os.environ.get("GOODBOY_ROOT", HERE.parents[3]))
    driver = root.resolve() / "build" / "goodboy"
    if not driver.is_file():
        sys.exit("Build the Goodboy kit first or set GOODBOY_ROOT to the repository root")
    if args.csv:
        args.csv.mkdir()
    with tempfile.TemporaryDirectory(prefix="questions-") as tmp:
        exes = {}
        for policy in POLICIES[1:]:
            exe = Path(tmp) / policy
            subprocess.run([driver, "release", exe, HERE / f"{policy}.boy"],
                           env=dict(os.environ, TMPDIR=tmp), check=True)
            exes[policy] = exe
        exes["fair"] = exes["dose"]
        check(exes, args.sample, args.csv)


if __name__ == "__main__":
    main()
