"""Compile branching folds by running a user-written search over observations."""
import ast
import math
import sys
from collections import defaultdict
from fractions import Fraction as Q
from functools import reduce
from pathlib import Path

from emitter import emit


class Limit(Exception):
    """A proof or a diagnostic would exceed this compiler's budget."""


class Refuted(Exception):
    """Two reachable prefixes were distinguished by an actual continuation."""


def bounded(value):
    if abs(value) >= 1 << 4096:
        raise Limit("integer expansion limit")
    return value


# A polynomial maps a sorted tuple of variable names to a coefficient.
def plus(p, q, k=1):
    r = p.copy()
    for m, v in q.items():
        r[m] = bounded(r.get(m, 0) + k*v)
        if not r[m]:
            del r[m]
    if len(r) > 4096:
        raise Limit('polynomial size limit')
    return r


def times(p, q):
    if len(p)*len(q) > 20000 or (p and q and
            max(map(len, p)) + max(map(len, q)) > 64):
        raise Limit("polynomial expansion limit")
    r = defaultdict(int)
    for a, u in p.items():
        for b, v in q.items():
            key = tuple(sorted(a+b))
            r[key] = bounded(r[key] + u*v)
    if len(r) > 4096:
        raise Limit("polynomial size limit")
    return {m: v for m, v in r.items() if v}


def const(n):
    return {(): bounded(n)} if n else {}


def substitute(p, env):
    return reduce(plus, (reduce(times, (env[x] for x in m), const(v))
                         for m, v in p.items()), {})


def read_poly(src, variables):
    def visit(n):
        if isinstance(n, ast.Name) and n.id in variables:
            return {(n.id,): 1}
        if isinstance(n, ast.Constant) and type(n.value) is int:
            return const(n.value)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return plus({}, visit(n.operand), -1)
        if isinstance(n, ast.BinOp):
            f = {ast.Add: plus, ast.Sub: lambda p, q: plus(p, q, -1),
                 ast.Mult: times}.get(type(n.op))
            if f:
                return f(visit(n.left), visit(n.right))
        raise ValueError("expected polynomial in " + str(variables))
    if not src.isascii():
        raise ValueError("expected ASCII polynomial")
    return visit(ast.parse(src.strip(), mode="eval").body)


def lines(path):
    with open(path, encoding="utf8") as f:
        for number, line in enumerate(f, 1):
            if number > 1024 or len(line) > 4096:
                raise Limit("source size limit")
            s = line.partition("#")[0].strip()
            if s:
                yield s


def parse(path):
    src = lines(path)
    tag, decls = next(src).split(None, 1)
    if tag != "start":
        raise ValueError("expected start")
    initial = {}
    for field in decls.split(","):
        name, value = map(str.strip, field.split("="))
        if not name.isascii() or not name.isidentifier() or name in initial:
            raise ValueError("invalid or duplicate variable " + name)
        initial[name] = bounded(int(value))
    names = list(initial)
    if len(names) > 64:
        raise Limit("too many variables")
    rules, answer = {}, None
    for s in src:
        if s.startswith("read "):
            if answer is not None:
                raise ValueError("duplicate read")
            answer = read_poly(s[5:], names)
            continue
        token, rhs = map(str.strip, s.split(":"))
        if len(token) != 1 or not token.isascii() or not token.isalpha() or token in rules:
            raise ValueError("expected a fresh single letter")
        rules[token] = []
        for branch in rhs.split("|"):
            parts = branch.split(",")
            if len(parts) != len(names):
                raise ValueError("wrong update arity")
            rules[token].append(dict(zip(names, (read_poly(x, names) for x in parts))))
    if answer is None or not rules:
        raise ValueError("need rules and read")
    if sum(map(len, rules.values())) > 64:
        raise Limit("too many alternative updates")
    return initial, rules, answer


def pull(p, branches):
    # The sum of p after one token, expressed in the old variables.
    return reduce(plus, (substitute(p, env) for env in branches), {})


def lead(p):
    return max(p, key=lambda m: (len(m), m))


def show(p):
    # Retain the summation order for exact replay at the expansion bound.
    s = ""
    for m in p:
        v = p[m]
        sign = (" - " if s else "-") if v < 0 else (" + " if s else "")
        s += sign + "*".join(([] if m and abs(v) == 1 else [str(abs(v))]) + list(m))
    return s or "0"


def primitive(p):
    den = 1
    for v in p.values():
        den = bounded(math.lcm(den, Q(v).denominator))
    nums = [int(v*den) for v in p.values()]
    g = math.gcd(*nums) * (1 if p[lead(p)] > 0 else -1)
    return {m: bounded(v//g) for m, v in zip(p, nums)}


class Span:
    """Exact elimination. Each pivot remembers how to rebuild it from the bank."""
    def __init__(self):
        self.bank = []
        self.rows = {}

    def divide(self, p):
        coords = {}
        for m in sorted(self.rows, key=lambda t: (len(t), t), reverse=True):
            if m in p:
                row, recipe = self.rows[m]
                k = Q(p[m], row[m])
                bounded(k.numerator)
                bounded(k.denominator)
                p = plus(p, row, -k)
                coords = plus(coords, recipe, k)
        return p, coords

    def enter(self, p):
        rem, c = self.divide(p)
        if rem:
            self.rows[lead(rem)] = rem, plus({len(self.bank): 1}, c, -1)
            self.bank.append(p)


def method(path, start, prior=()):
    """Bind the research program once. Neither proposals nor probes can alter a rule."""
    names = {"answer", "empty", "bank", "unit", "prior"}
    code, probes = [], {"prior": list(prior)}
    choice, preference = None, None
    for line in lines(path):
        left, rhs = map(str.strip, line.split("="))
        if left == "prefer":
            order = tuple(rhs.split())
            if preference or not order or set(order) - {"registers", "divisions", "terms", "borrowed"}:
                raise ValueError("expected an ordering of registers, divisions, terms and borrowed")
            preference = order
            continue
        if left.startswith("vary "):
            group = left[5:].strip()
            candidates = [item.strip() for item in rhs.split("+")]
            if (choice or not group.isidentifier() or not group.isascii() or group in names
                    or group in ("seed", "grow") or any(k not in probes for k in candidates)):
                raise ValueError("vary needs a fresh name and a list of probes or prior")
            choice = group
            probes[group] = [p for k in candidates for p in probes[k]]
            names.add(group)
            continue
        probe = left.startswith("probe ")
        name = left[6:].strip() if probe else left
        if not name.isascii() or not name.isidentifier() or name in names:
            raise ValueError("invalid or duplicate binding " + name)
        if probe:
            if name in ("seed", "grow"):
                raise ValueError("expected a pipeline for " + name)
            probes[name] = [read_poly(rhs, start)]
        else:
            paths = [[w.strip() for w in pipe.split("|")] for pipe in rhs.split("+")]
            for source, *_ in paths:
                if source not in names:
                    raise ValueError("unknown question list " + source)
            code.append((name, paths))
        names.add(name)
    if not {"seed", "grow"} <= names:
        raise ValueError("a method must bind seed and grow")
    if bool(choice) != bool(preference):
        raise ValueError("use vary and prefer together")
    return (code, probes), choice, preference


def research(program, space, rules, answer, initial):
    code, probes = program
    env = dict(bank=space.bank[:], answer=[answer], empty=[], unit=[const(1)])
    env.update(probes)
    ops = {
        "pull": lambda ps: (pull(p, b) for p in ps for b in rules.values()),
        "atoms": lambda ps: ({m: 1} for p in ps for m in p),
        "origin": lambda ps: (const(p.get((), 0)) for p in ps),
        "residual": lambda ps: (space.divide(p)[0] for p in ps),
        "cheap": lambda ps: sorted(ps, key=lambda p: (len(p), sum(map(len, p)))),
        "first": lambda ps: ps[:1],
    }
    remaining = 32768

    def collect(questions):
        nonlocal remaining
        batch = []
        for p in questions:
            remaining -= 1 + len(p)
            if remaining < 0:
                raise Limit("method expansion limit")
            if p:
                batch.append(p)
        return batch

    for name, pipelines in code:
        batch = []
        for source, *steps in pipelines:
            ps = env[source]
            for op in steps:
                if op not in ops:
                    raise ValueError("unknown transformation " + op)
                ps = collect(ops[op](ps))
            batch.extend(collect(ps))
        env[name] = batch
    return env["seed" if initial else "grow"]


def prove(space, rules, answer):
    def check(p):
        rem, c = space.divide(p)
        if rem:
            raise ValueError("unexplained " + show(rem))
        # Verify the identity from scratch, independently of the pivot rows.
        rebuilt = {}
        for i, k in c.items():
            rebuilt = plus(rebuilt, space.bank[i], k)
        if rebuilt != p:
            raise ArithmeticError("bad certificate")
        return c
    output = check(answer)
    rows = {}
    for t, branches in rules.items():
        try:
            rows[t] = [check(pull(p, branches)) for p in space.bank]
        except ValueError as e:
            raise ValueError("not closed on " + t + ", " + str(e)) from e
    return rows, output


def evaluate(p, state):
    total = 0
    for monomial, coefficient in p.items():
        v = coefficient
        for x in monomial:
            v = bounded(v * state[x])
        total = bounded(total + v)
    return total


def witness(start, rules, answer, bank):
    # A failed identity on unrestricted states need not imply a reachable
    # conflict. Only a concrete pair of histories can justify refutation.
    level, keys, seen = [("", [start])], {}, {}
    for depth in range(8):
        following = []
        for word, worlds in level:
            scores = [sum(evaluate(p, w) for w in worlds) for p in [answer] + bank]
            keys[word] = tuple(scores[1:])
            for cut in range(depth, -1, -1):
                u, tail = word[:cut], word[cut:]
                prev, other = seen.setdefault((keys[u], tail), (u, scores[0]))
                if scores[0] != other:
                    return (f"collision: {prev!r} and {u!r} agree on every register. "
                            f"Append {tail!r}: {other} vs {scores[0]}.")
        if (depth >= 7 or sum(map(len, rules.values()))**(depth+1) *
                (len(bank) + len(start) + 1) > 131072):
            break
        # Check all collisions at this depth before expanding a deeper prefix.
        for word, worlds in level:
            for token, branches in rules.items():
                try:
                    children = [{x: evaluate(p, w) for x, p in env.items()}
                                for env in branches for w in worlds]
                except Limit:
                    continue
                following.append((word+token, children))
        level = following
    return None


def solve(spec, program, trace):
    start, rules, answer = spec
    space = Span()
    for turn in range(65):
        old = len(space.bank)
        for p in research(program, space, rules, answer, turn == 0):
            if p:
                space.enter(primitive(p))
                if len(space.bank) > 64:
                    raise Limit("register capacity exceeded")
        if trace:
            for i, p in enumerate(space.bank[old:], old):
                print(f"round {turn}  r{i} = sum({show(p)})", file=sys.stderr)
        if len(space.bank) == old and turn > 0:
            try:
                rows, output = prove(space, rules, answer)
            except ValueError as err:
                detail = witness(start, rules, answer, space.bank)
                if detail:
                    raise Refuted(f"{err}\n{detail}") from err
                raise Limit(f"{err}. No short reachable collision found.") from err
            try:
                emit(start, space.bank, rows, output, validate_only=True)
            except ValueError as err:
                raise Limit(str(err)) from err
            if trace:
                divisions = size(space.bank, rows, output)["divisions"]
                print(f"verified {len(space.bank)} registers, {divisions} divided rows",
                      file=sys.stderr)
            return space.bank, rows, output
    raise Limit("search limit reached")


def size(bank, rows, output):
    equations = [eq for matrix in [*rows.values(), [output]] for eq in matrix]
    return dict(registers=len(bank), terms=sum(map(len, equations)),
                divisions=sum(any(Q(v).denominator > 1 for v in eq.values()) for eq in equations))


def subsets(n):
    # Do not enumerate the powerset. Contrast the whole list with no memory,
    # each single deletion, and each singleton. Avoid repeated trials.
    yield ()
    if n:
        whole = tuple(range(n))
        yield whole
        if n > 1:
            for i in whole:
                yield whole[:i] + whole[i+1:]
        if n > 2:
            for i in whole:
                yield (i,)


def experiment(spec, recipe, trace):
    program, vary, preference = recipe
    if vary is None:
        return solve(spec, program, trace)
    code, probes = program
    pool = probes[vary]
    if len(pool) > 16:
        raise Limit("vary supports up to 16 questions")
    winner = score = None
    for ids in subsets(len(pool)):
        trial = code, probes | {vary: [pool[i] for i in ids]}
        try:
            candidate = solve(spec, trial, False)
        except (Limit, Refuted, ValueError) as err:
            if trace:
                print(f"trial {ids}: discarded ({err})", file=sys.stderr)
            continue
        metrics = dict(size(*candidate), borrowed=len(ids))
        key = tuple(metrics[name] for name in preference)
        if trace:
            print(f"trial {ids}: {metrics}", file=sys.stderr)
        if score is None or key < score:
            winner, score = (ids, candidate), key
    if winner is None:
        raise Limit("no verified alternative in this experiment")
    ids, result = winner
    if trace:
        print(f"kept {vary} {ids}, score {score}", file=sys.stderr)
        for i, p in enumerate(result[0]):
            print(f"r{i} = sum({show(p)})", file=sys.stderr)
    return result


def export(bank):
    declarations = [f"probe r{i} = {show(p)}" for i, p in enumerate(bank)]
    if any(len(line) >= 4096 for line in declarations):
        raise Limit("derived probe exceeds the source line limit")
    for line in declarations:
        print(line)
    print("seed = " + (" + ".join(f"r{i}" for i in range(len(bank))) or "empty"))
    print("grow = empty")


def main(command, *args):
    path = ideas = old = None
    trace = False
    for arg in args:
        if arg == "--explain":
            trace = True
        elif arg.startswith("--prior=") and not old:
            old = arg.split("=", 1)[1]
        elif arg.startswith("--ideas=") and not ideas:
            ideas = arg.split("=", 1)[1]
        elif arg.startswith("-") or path is not None:
            raise ValueError("expected [--explain] [--ideas=FILE] [--prior=FILE] FILE.boy")
        else:
            path = arg
    if not path or command not in ("check", "derive", "emit"):
        raise ValueError("expected check, derive or emit and a source file")
    spec = parse(path)
    prior = ()
    if old:
        stored, sweep, _ = method(old, spec[0])
        if sweep:
            raise ValueError("pass the result of derive as prior")
        prior = research(stored, Span(), spec[1], spec[2], True)
    recipe = method(ideas or Path(__file__).with_name("count.boy"), spec[0], prior)
    bank, rows, output = experiment(spec, recipe, trace)
    if command == "derive":
        export(bank)
    elif command == "emit":
        emit(spec[0], bank, rows, output)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Refuted as err:
        print(f"refuted: {err}", file=sys.stderr)
        sys.exit(3)
    except (Limit, RecursionError) as err:
        print(f"inconclusive: {err}", file=sys.stderr)
        sys.exit(4)
    except (OSError, ValueError, SyntaxError, StopIteration) as err:
        print(f"invalid input: {err}", file=sys.stderr)
        sys.exit(2)
