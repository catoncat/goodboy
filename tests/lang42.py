#!/usr/bin/env python3
"""Check lexical boundaries, locations and arena growth using Goodboy emit."""
import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory


def verify(compiler, folder):
    src = folder / "input.boy"
    blank = folder / "blank.boy"
    blank.write_bytes(b"// no declarations\r\n/**/")
    count = 0

    def check(source, error=None, contains=()):
        nonlocal count
        src.write_bytes(source.encode() if isinstance(source, str) else source)
        p = run([compiler, "emit", blank, src], capture_output=True, timeout=20)
        if error:
            expected = error.format(src=src).encode() + b"\n"
            if p.returncode != 1 or p.stderr != expected or p.stdout:
                raise SystemExit(f"case {count}: expected {expected!r}, got {p.returncode} "
                                 f"{p.stderr[:250]!r} {p.stdout[:100]!r}")
        elif p.returncode or p.stderr or not p.stdout or any(s not in p.stdout for s in contains):
            raise SystemExit(f"case {count}: {p.returncode} {p.stderr[:250]!r} {p.stdout[:100]!r}")
        count += 1

    check("", "goodboy: no source declarations")
    check(" \r\n\t\f\v// comment", "goodboy: no source declarations")
    check("fn main() {}\0", "{src}: invalid source or larger than 1 MiB")
    check("fn main() {\n  /* hi\nthere */ undefined();\n}",
          "{src}:3:10: error: unknown function 'undefined'")
    check("\r\n\t\v\f#", "{src}:2: preprocessor directives are not part of Goodboy")
    check("\n/* first\n\n", "{src}:2: unterminated comment")
    check('fn main() {\n print("x\n"); }', "{src}:2: newline in literal")
    check('fn main() {\n print("x', "{src}:2: unterminated literal")
    check("(\n{\n[\n", "{src}:3: unclosed delimiter")
    check("\n\n)", "{src}:3: unmatched closing delimiter")
    check("(\n]", "{src}:2: mismatched delimiter")
    check("(" * 257, "{src}:1: nesting limit")
    check('fn main() { print(show(1.2.3)); }', "{src}:1:28: error: expected identifier, found '3'")
    check("fn main() { let z = 0. 1; }", "{src}:1:24: error: expected identifier, found '1'")
    check("fn main() { let " + "a" * 95 + " = 0; }")
    check("fn main() { let " + "a" * 96 + " = 0; }",
          "{src}:1:17: error: expected identifier, found '" + "a" * 96 + "'")
    check('fn main() { print(""); print("} {"); print(show(00.125)); }',
          contains=(b'{"",0}', b'{"} {",3}'))
    check("""fn main() { let z=0u;
        if z <= 0u && z >= 0u && z==0u || z!=0u { print(show((z<<1u)>>1u)); }
    }""")
    # Force a value larger than one 64 KiB arena chunk, then emit another one.
    long = "Za" * 40000
    check('fn main() { print("' + long + '"); print("tail"); }',
          contains=(long.encode(), b'{"tail",4}'))
    limit = 1 << 18
    check("<=" * (limit // 2) + "\n;", "{src}:2: too many tokens")
    check("1.2 " * (limit // 3) + "1.2", "{src}:1: too many tokens")
    full = b"fn main() {}".ljust(1 << 20, b" ")
    check(full)
    check(full + b" ", "{src}: invalid source or larger than 1 MiB")
    print(f"lexer: {count} source, location, token and arena boundary cases passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=Path("build/goodboy"))
    with TemporaryDirectory(prefix="goodboy-lang42-") as temp:
        verify(parser.parse_args().compiler.resolve(), Path(temp))
