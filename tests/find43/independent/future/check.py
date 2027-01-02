"""Replay the emitted subset directly, without invoking the compiler or a solver."""
from collections import Counter
from itertools import product
from math import prod
import re

from hidden import tasks

HEADER = re.compile(
    r"discover fn target\((\w+: u32(?:, \w+: u32)*)\) -> u32 over "
    r"\((\d+u(?:, \d+u)*)\) \{\s*first (\w+) in (\d+)u \{ ([^{};]+) \}\s*\}\s*"
)
PREC = {op: rank for rank, group in enumerate(
    ("||", "&&", "&", "== !=", "< <= > >=", "+ -", "* / %"), 1)
        for op in group.split()}


def predicate(body, names):
    # Parse Goodboy precedence first. Generate only parenthesized, type-checked
    # operations on local tuple slots and decimal constants, preserving laziness.
    tokens = re.findall(r"\w+|&&|\|\||[!<>=]=|\S", body) + [""]
    pos = 0

    def parse(level=1):
        nonlocal pos
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            expr, kind = parse()
            assert tokens[pos] == ")"
            pos += 1
        elif re.fullmatch(r"[0-9]+u", tok):
            expr, kind = str(int(tok[:-1])), int
            assert int(expr) < 2**32
        else:
            expr, kind = f"x[{names.index(tok)}]", int
        while PREC.get(tokens[pos], 0) >= level:
            op = tokens[pos]
            pos += 1
            rhs, other = parse(PREC[op] + 1)
            assert kind is other
            if op in ("&&", "||"):
                assert kind is bool
                logic = "and" if op == "&&" else "or"
                expr = f"({expr} {logic} {rhs})"
            else:
                assert kind is int
                expr = f"({expr} {'//' if op == '/' else op} {rhs})"
                if op in ("+", "-", "*", "/", "%", "&"):
                    expr = f"({expr} & 4294967295)"
                else:
                    kind = bool
        return expr, kind

    code, kind = parse()
    assert kind is bool and pos == len(tokens) - 1
    return eval("lambda *x: " + code, {"__builtins__": {}})


def main():
    cases = tasks()
    assert type(cases) is list and len(cases) == 24 and cases == tasks()
    assert sorted(Counter(t[0] for t in cases).values()) == [6] * 4
    seen = set()
    nonmonotone = False
    for family, dims, source, table in cases:
        assert isinstance(family, str) and family
        assert type(dims) is tuple and 1 <= len(dims) <= 4
        assert all(type(n) is int and n > 0 for n in dims)
        assert type(table) is list and 40 <= len(table) == prod(dims) <= 900
        assert tuple(table) not in seen
        seen.add(tuple(table))
        args, sizes, var, bound, body = HEADER.fullmatch(source).groups()
        names = [a.split(":")[0] for a in args.split(", ")] + [var]
        assert len(set(names)) == len(names) == len(dims) + 1
        assert all(re.fullmatch(r"[a-z][a-z0-9_]*", n) for n in names)
        assert dims == tuple(int(d[:-1]) for d in sizes.split(", "))
        bound = int(bound)
        assert 1 <= bound <= 256 and bound * prod(dims) <= 1048576
        test = predicate(body, names)
        for point, answer in zip(product(*map(range, dims)), table, strict=True):
            assert type(answer) is int and 0 <= answer < bound
            for candidate in range(bound):
                accepted = test(*point, candidate)
                if candidate <= answer:
                    assert accepted == (candidate == answer), (family, point, candidate)
                elif not accepted:
                    nonmonotone = True
    assert nonmonotone
    print("PASS")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    main()
