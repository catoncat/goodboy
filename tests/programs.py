"""Compile and compare two standalone Goodboy utilities with Python oracles."""

import argparse
from pathlib import Path
import random
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
TALLY = ROOT / "examples/tally.boy"
LEDGER = ROOT / "examples/ledger.boy"
LIB = ROOT / "examples/ledger_lib.boy"


def run(*command, data=b"", want=None, status=0):
    result = subprocess.run(command, input=data, capture_output=True, timeout=30)
    if result.returncode != status or (want is not None and result.stdout != want):
        raise SystemExit(
            f"{str(command)[:400]} returned {result.returncode}, expected {status}\n"
            f"input {data[:96]!r}, expected {str(want)[:240]}, "
            f"got {result.stdout[:240]!r}\n{result.stderr[:500]!r}"
        )


def tally(data):
    # Split only on LF. A lone CR is content, even at the end of the input.
    *lines, tail = data.split(b"\n")
    lines = [line.removesuffix(b"\r") for line in lines]
    if tail:
        lines.append(tail)
    words = sum(len(line.split()) for line in lines)
    size = sum(map(len, lines))
    return f"{len(lines)} lines, {words} words, {size} content bytes\n".encode()


def money(n):
    whole, fraction = divmod(abs(n), 100)
    return f"{'-' if n < 0 else ''}{whole}.{fraction:02d}"


def ledger(args):
    if not args or len(args) % 3:
        return b"Usage: ledger NAME CENTS QUANTITY [NAME CENTS QUANTITY ...]\n"
    total = 0
    lines = []
    for name, price, quantity in zip(args[::3], args[1::3], args[2::3]):
        amount = int(price) * int(quantity)
        total += amount
        lines.append(f"{name} x {int(quantity)} = {money(amount)}")
    return ("\n".join([*lines, f"Total = {money(total)}"]) + "\n").encode()


def cases():
    rng = random.Random(0x6D6F6E6579)
    streams = [
        b"", b"\n\n", b"\r\n\r\n", b"\ta b  c\r\nlast line", b"\x00a\r\n\xffb\r",
        "一 二\n咖啡 ☕\n".encode(), b"a\vb\fc\rd\n", b"x" * 50003 + b"\nend",
    ]
    streams += [rng.randbytes(n) for n in (1, 63, 511, 512, 513, 4096, 65537)]
    orders = [
        [], ["tea", "125"], ["green tea", "125", "3", "cake", "405", "2"],
        ["退货", "+007", "-1", "coffee ☕", "299", "0"], ["--", "1", "-100"],
        ["min", "-9223372036854775808", "1"], ["max", "9223372036854775807", "1"],
    ]
    for n in (1, 3, 8, 37, 103):
        order = []
        for i in range(n):
            order.extend([f"item {i}", str(rng.randrange(50000)), str(rng.randrange(-5, 9))])
        orders.append(order)
    return streams, orders


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", nargs="?", type=Path, default=ROOT / "build/goodboy")
    parser.add_argument("--mode", choices=("build", "release", "both"), default="both")
    args = parser.parse_args()
    cc = args.compiler.resolve()
    streams, orders = cases()
    run(cc, "check", TALLY)
    run(cc, "check", LEDGER, LIB)
    run(cc, "run", TALLY, data=streams[3], want=tally(streams[3]))
    run(cc, "run", LEDGER, LIB, "--", *orders[3], want=ledger(orders[3]))
    bad = ("", " 1", "1.25", "-", "9223372036854775808", "-9223372036854775809")
    modes = ("build", "release") if args.mode == "both" else (args.mode,)
    with tempfile.TemporaryDirectory(prefix="goodboy-programs-") as directory:
        app = Path(directory) / "test program"
        for mode in modes:
            run(cc, mode, app, TALLY)
            for data in streams:
                run(app, data=data, want=tally(data))
            # Declarations must be visible regardless of command-line file order.
            run(cc, mode, app, LIB, LEDGER)
            for order in orders:
                run(app, *order, want=ledger(order))
            for price in bad:
                run(app, "tea", price, "1", want=b"", status=2)
            print(f"{mode} passed {len(streams)} input streams, {len(orders)} orders, "
                  f"and {len(bad)} malformed prices")


if __name__ == "__main__":
    main()
