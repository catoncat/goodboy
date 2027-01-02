"""Compare four checked parser variants without changing the fighter or compiler."""
import argparse
import json
from pathlib import Path
import random
import resource
import runpy
import statistics
import subprocess
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parents[1]
FIGHTER = ROOT / "fighters/goodboy"
VARIANTS = ("scalar", "grouped", "flat", "flat4")

QUAD = """\
if len(text) - i >= 4u {
    let a = text[i] - 48u;
    let b = text[i + 1u] - 48u;
    let c = text[i + 2u] - 48u;
    let d = text[i + 3u] - 48u;
    if a < 10u && b < 10u && c < 10u && d < 10u {
        v = (a * 10u + b) * 100u + c * 10u + d;
        i = i + 4u;
    }
}
"""


def rewrite(source, variant, changed):
    """Flatten just one multiplication loop. Keep recursive descent for parentheses."""
    # Normalize back to the scalar version if the candidate has been adopted.
    quad = textwrap.indent(QUAD, " " * 16)
    source = source.replace(quad, "")
    if variant in ("grouped", "flat4"):
        mark = "                while text[i] - 48u < 10u {"
        if source.count(mark) != 1:
            raise ValueError("expected one scalar digit scanner")
        source = source.replace(mark, quad + mark)
    if variant in ("flat", "flat4"):
        start = source.index("    while true {")
        end = source.index("        if sign ==", start)
        finish = source.index("            if op !=", start)
        body = textwrap.dedent(source[source.index("            while text[i]", start):finish])
        op = "    var op = 42u;\n" if changed else ""
        reset = "        op = 42u;\n" if changed else ""
        skip = "op == 42u || op == 47u" if changed else "op == 42u"
        if not changed:
            body = body.replace("op = text[i];", "let op = text[i];")
        source = (source[:start] + "    var term = 1u;\n" + op + "    while true {\n" +
                  textwrap.indent(body, " " * 8) + f"        if {skip} {{ continue; }}\n" +
                  source[end:].replace("        sign = op;\n", "        sign = op;\n        term = 1u;\n" + reset))
    return source


def build(cc, tmp, changed, export):
    folder = "changes" if changed else "jobs"
    original = (FIGHTER/folder/"parse.boy").read_text()
    suite = []
    for variant in VARIANTS:
        code = rewrite(original, variant, changed)
        if export:
            target = export/folder/(variant + ".boy")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(code)
        code = code.replace("expression", "expr_" + variant).replace("Parsed", "Parsed_" + variant)
        suite.append(code.replace("job parse(", "job " + variant + "("))
    src, app = tmp/"suite.boy", tmp/"suite"
    src.write_text("\n".join(suite))
    subprocess.run([cc, "release", app, FIGHTER/"jobs/aux.boy", src], check=True, timeout=40)
    # Direct parser calls with no generator. Verify that the cursor consumed the full input.
    probes = []
    for variant in VARIANTS:
        probe = "let a_" + variant + " = expr_" + variant + "(s, 0u, 7u);"
        value = f"a_{variant}.value"
        probes.append(probe + f' if a_{variant}.at != len(s) {{ panic("short read"); }}')
        if changed:
            probes.append(f'if a_{variant}.zero {{ print("zero"); }} else {{ print(show({value})); }}')
        else:
            probes.append(f'print(show({value}));')
    client = tmp/"client.boy"
    client.write_text("\n".join(code.split("job ")[0] for code in suite) +
                      '\nfn main() { each i in argc() { let s = arg(i) + "\\0";\n' +
                      "\n".join(probes) + "\n} }\n")
    subprocess.run([cc, "release", tmp/"client", client], check=True, timeout=40)
    tests = [("0", 0), ("  x  ", 7), ("(1234-x)*(8 + 9)", 1227*17), ("3+4*5-8", 15),
             ("(" * 48 + "00001234567890" + ")" * 48, 1234567890),
             ("(x+(x*7)-9)*0000", 0), ("7-8*05", 7-40)]
    for n in range(1, 26):
        val = "9876543210" * 3
        tests.append((val[:n] + "+3", int(val[:n])+3))
    if changed:
        tests.extend([("42/2*3", 63), ("x / (x-x)", None), ("1+(2/(3*0))", None),
                      ("(1-2)/3", 0xffffffff//3), ("09 / 03 / 03", 1), ("x + 10/3*4", 19)])
    out = subprocess.check_output([tmp/"client", *(s for s, _ in tests)], text=True, timeout=5)
    expected = ["zero" if v is None else str(v & 0xffffffff) for _, v in tests for _ in VARIANTS]
    if out.splitlines() != expected:
        raise ValueError((expected, out))
    print(folder, len(tests), "independent expressions passed per variant", flush=True)
    return app


def verify(app, upstream, changed):
    rng = random.Random(0x331052)
    oracle = runpy.run_path(str(upstream/"engine/oracle.py"))["changed" if changed else "answer"]
    rows = {}
    for n, rounds in [(1, 0), (1, 1), (2, 4), (9, 3), (35, 7), (222, 4), (1234, 7)]:
        for seed in (0, 4294967295, rng.getrandbits(32)):
            args = f"{seed} {n} {rounds}"
            rows[args] = oracle("parse " + args)
    if not changed:
        answers = json.loads((ROOT/"evidence/v3/v7.json").read_text())["answers"]["parse"]
        for i, answer in enumerate(answers):
            rows[f"{2774813107 + 7919*i} 4000 40"] = answer
    else:
        for line in (ROOT/"tests/changes.txt").read_text().splitlines():
            if line.startswith("parse "):
                args, answer = line[6:].rsplit(" ", 1)
                rows[args] = answer
    batch = "".join(f"{v} {args}\n" for args in rows for v in VARIANTS)
    out = subprocess.check_output([app], input=batch, text=True, timeout=40)
    if out.splitlines() != [a for a in rows.values() for _ in VARIANTS]:
        raise ValueError("generated expression mismatch")
    print(len(rows), "reference jobs passed per variant", flush=True)


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def measure(app, laps):
    rng = random.Random(490717211)
    for terms, rounds in ((4000, 40), (1801, 17)):
        timings = {v: [] for v in VARIANTS}
        for lap in range(laps + 1):
            rows = [f"{rng.getrandbits(32)} {terms} {rounds}\n" for _ in range(5)]
            order = list(VARIANTS)
            rng.shuffle(order)
            ref = None
            for variant in order:
                batch = "".join(variant + " " + q for q in rows).encode()
                start = cpu()
                actual = subprocess.check_output([app], input=batch, timeout=20)
                duration = (cpu() - start) * 1000 / len(rows)
                if ref is None:
                    ref = actual
                if actual != ref:
                    raise ValueError(f"timing disagreement for {variant}")
                if lap:
                    timings[variant].append(duration)
        print(terms, rounds, "median CPU ms/request",
              {v: round(statistics.median(values), 4) for v, values in timings.items()}, flush=True)
        print("median paired scalar speedup",
              {v: round(statistics.median(a/b for a, b in zip(timings["scalar"], values)), 3)
               for v, values in timings.items()}, flush=True)


def holdout(cc, tmp):
    """Compare independent executables under another sequence of seeds."""
    rng = random.Random(13001088)
    names = ("scalar", "grouped")
    for folder in ("jobs", "changes"):
        source = (FIGHTER/folder/"parse.boy").read_text()
        for name in names:
            src = tmp/(name + ".boy")
            src.write_text(rewrite(source, name, folder == "changes"))
            subprocess.run([cc, "release", tmp/name, FIGHTER/"jobs/aux.boy", src], check=True, timeout=40)
        for terms, rounds in ((4000, 40), (2573, 22)):
            pairs = []
            for lap in range(10):
                data = "".join(f"parse {rng.getrandbits(32)} {terms} {rounds}\n" for _ in range(6)).encode()
                ref, times = None, {}
                for name in names[::1 if lap % 2 else -1]:
                    start = cpu()
                    actual = subprocess.check_output([tmp/name], input=data, timeout=20)
                    times[name] = (cpu() - start) * 1000 / 6
                    if ref is None:
                        ref = actual
                    if actual != ref:
                        raise ValueError("standalone results differ")
                if lap:
                    pairs.append((times["scalar"], times["grouped"]))
            print(folder, terms, rounds, "median CPU ms/request",
                  round(statistics.median(a for a, b in pairs), 4),
                  round(statistics.median(b for a, b in pairs), 4),
                  "paired speedup", round(statistics.median(a/b for a, b in pairs), 3),
                  "wins", sum(a > b for a, b in pairs), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", nargs="?", type=Path, default=ROOT/"build/goodboy")
    parser.add_argument("--arena", type=Path, default=ROOT/"build/repos/leaderboards")
    parser.add_argument("--export", type=Path, help="write candidate .boy files into this scratch directory")
    parser.add_argument("--laps", type=int, default=6)
    parser.add_argument("--holdout", action="store_true", help="also run a separate two-binary comparison")
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="parse4-") as folder:
        for changed in (False, True):
            app = build(opts.compiler.resolve(), Path(folder), changed, opts.export)
            verify(app, opts.arena, changed)
            if opts.laps:
                measure(app, opts.laps)
        if opts.holdout:
            holdout(opts.compiler.resolve(), Path(folder))
