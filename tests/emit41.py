#!/usr/bin/env python3
"""Check that shorter C expressions preserve Goodboy evaluation order."""
import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

LIBRARY = """
struct Row { value: u32 }
struct Box { r: Row }
fn bump(xs: [Box]) -> u32 {
    xs[0u].r.value = xs[0u].r.value + 1u;
    return xs[0u].r.value;
}
fn side() -> u32 { print("RHS"); return 4u; }
"""
PROGRAM = r'''
fn main() {
    let xs = new Box[1u];
    let alias = xs;
    ((xs[0u]).r).value = 3u;
    let n = xs[0u].r.value * 100u + bump(alias);
    xs[0u].r.value = (xs[0u].r.value << 2u) + bump(alias);
    print(show(n));
    print(show(xs[0u].r.value));
    if (n << 1u) == (n << 1u) && (true || 1u / 0u == 3u) {
        print(show(000009u));
        print(show(000099));
    }
    print(show(CHAIN));
    print("??/\0\t\"\\LONG");
}
'''
TRAP = 'fn main() { let xs = new Box[1u]; ((xs[1u]).r).value = side(); }'


def verify(compiler, folder):
    lib, src, app = folder / "lib.boy", folder / "main.boy", folder / "app"
    lib.write_text(LIBRARY)
    chunk = "abcZ90" * 1300
    expected = b'304\n21\n9\n99\n1025\n??/\0\t"\\' + chunk.encode() + b"\n"
    code = PROGRAM.replace("CHAIN", " + ".join(["1u"] * 1025)).replace("LONG", chunk)
    for mode in ("build", "release"):
        for text in (code, TRAP):
            src.write_text(text)
            run([compiler, mode, app, lib, src], check=True, timeout=45)
            result = run([app], capture_output=True, timeout=5)
            if text == TRAP:
                if result.returncode <= 0 or result.stdout or b"index out of bounds" not in result.stderr:
                    raise SystemExit(f"{mode} did not trap before the RHS call: {result!r}")
            elif result.returncode or result.stdout != expected or result.stderr:
                raise SystemExit(f"{mode}: {result.returncode}, {result.stdout[:100]!r}, {result.stderr!r}")
        print(f"{mode}: field aliases, short circuit, decimal literals, long chains and early traps passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=Path("build/goodboy"))
    with TemporaryDirectory(prefix="goodboy-emit41-") as temp:
        verify(parser.parse_args().compiler.resolve(), Path(temp))
