"""Replay with nice -n 15 python3 -B outputs/check.py SNAPSHOT."""
import os
import re
import sys
from collections import Counter
from itertools import product
from math import prod
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory

from hidden import tasks


def verify(snapshot, tmp):
    cases = tasks()
    groups = Counter(family for family, *_ in cases)
    assert len(groups) == 4 and set(groups.values()) == {12}
    assert len({tuple(row) for *_, row in cases}) == len(cases)
    assert len({src for _, _, src, _ in cases}) == len(cases)
    functions, checks, expected = [], [], []
    for i, (_, dims, source, row) in enumerate(cases):
        assert isinstance(dims, tuple) and 1 <= len(dims) <= 3
        assert all(type(d) is int and d > 0 for d in dims)
        assert 50 <= prod(dims) == len(row) <= 1200
        assert isinstance(row, list) and len(set(row)) > 1
        assert all(type(y) is int and 0 <= y < 2**32 for y in row)
        # Every axis must influence at least one result.
        for j in range(len(dims)):
            stride = prod(dims[j+1:])
            assert any(row[k] != row[k-stride] for k in range(stride, len(row))
                       if k//stride % dims[j])
        box = ", ".join(f"{d}u" for d in dims)
        match = re.fullmatch(r"discover fn target\(([^()]+)\) -> u32 over \("
                             + re.escape(box) + r"\) (\{.*\})\s*", source, re.S)
        assert match and len(match[1].split(", ")) == len(dims)
        assert all(re.fullmatch(r"[a-z]+: u32", p) for p in match[1].split(", "))
        assert all(token in match[2] for token in ("let ", "if ", "return "))
        # Rename solely to link all unannotated functions in a single module.
        functions.append(f"fn case{i}({match[1]}) -> u32 {match[2]}")
        names = ["a", "b", "c"][:len(dims)]
        checks.extend(f"each {x} in {d}u {{" for x, d in zip(names, dims))
        checks.append(f"print(show(int(case{i}({', '.join(names)}))));")
        checks.extend("}" for _ in dims)
        expected.extend((i, p, y) for p, y in zip(product(*map(range, dims)), row))

    os.environ.update(TMPDIR=str(tmp), CLANG_MODULE_CACHE_PATH=str(tmp / "mod"))
    boy, c, frontend, exe = [tmp / s for s in ("all.boy", "all.c", "goodboy-cc", "app")]
    boy.write_text("\n".join(functions + ["fn main() {"] + checks + ["}"]))
    cc = ["cc", "-std=c11", "-O0", "-ffp-contract=off"]
    run([*cc, snapshot/"compiler/frontend.c", "-o", frontend], check=True)
    with c.open("wb") as output:
        run([frontend, boy], check=True, stdout=output)
    lib, runtime = snapshot/"stdlib", snapshot/"runtime"
    run([*cc, "-I", lib, "-I", runtime, c, *sorted(lib.glob("*.c")),
         runtime/"order.c", "-lm", "-o", exe], check=True)
    results = check_output([exe]).splitlines()
    assert len(results) == len(expected)
    for (i, p, y), actual in zip(expected, results):
        assert int(actual) == y, (i, p, y, actual)
    print("PASS: structure, axis influence, uniqueness, full compiler replay")


if __name__ == "__main__":
    work = Path(__file__).resolve().parents[1] / "work"
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work) as scratch:
        verify(Path(sys.argv[1]).resolve(), Path(scratch))
