"""Counterfactual diagnostic. Run from the kit root, redirect stdout to a TSV.

The only difference between the two training sets is which corridor breaks.
Both learners return a single leaf on this deliberately symmetric task. Match
that leaf to a native --report row, never select a recipe using test scores.
Recipe 0 uses the same solver without branch ranking. Recipe 20 is the legacy
solver. Counts are totals over the group, not timings or independent families.
"""
if not __debug__:
    raise RuntimeError('run without Python -O')

import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile


GB = Path(os.environ.get("GOODBOY", "build/goodboy")).resolve()
DATA = Path("tests/practice43/contrast")


def run(*args, stdin=""):
    return subprocess.run(args, input=stdin, text=True, check=True,
                          stdout=subprocess.PIPE, timeout=60).stdout


def inputs(name):
    return [tuple(row.split("\t")) for row in
            (DATA / (name + ".tsv")).read_text(encoding="ascii").splitlines()]


def measure(report, args):
    rows = [list(map(int, line.split())) for line in run(report, *args).splitlines()]
    assert [r[0] for r in rows] == list(range(21)), args
    answer = 1 if args[1] == "0" else 65
    assert all(len(r) == 9 and r[1] == answer for r in rows), (args, rows)
    return rows


def train(teacher, version, cases, reports, dest):
    lines = []
    for args in cases:
        lesson = run(teacher, *args)
        fields = list(map(int, lesson.split()))
        assert fields[0] == version and len(fields) == {91: 26, 92: 37}[version]
        expected = []
        for _, _, inspected, expanded, misses, _, _, ranked, hits in reports[args][:20]:
            cost = inspected + 2 * expanded + misses + ranked // 4 + hits
            expected.append(cost if version == 91 else expanded)
        assert fields[-20:] == expected, (args, fields[-20:], expected)
        lines.append(lesson)
    memory = run(GB, "remember", stdin="".join(lines))
    dest.write_text(memory, encoding="ascii")
    assert run(GB, "emit", "--read-experience", dest) == memory
    assert memory.startswith(str(version) + "99"), "a split tree needs per-case evaluation"
    return int(memory[4:6])


def check(model, tmp, writer):
    src = DATA / (model + ".boy")
    report = tmp / (model + "-report")
    run(GB, "practice", "--size", "--report", report, src)
    a, b = inputs("trainA"), inputs("trainB")
    assert len(a) == len(b) == 16 and all(
        x[1] == "1" and y == (x[0], "2", x[2]) for x, y in zip(a, b))
    training = {args: measure(report, args) for args in a + b}
    frozen = {}
    for tag, options in [(91, ["--size"]), (92, ["--behavior"])]:
        teacher = tmp / f"{model}-{tag}"
        run(GB, "practice", *options, teacher, src)
        pair = [train(teacher, tag, cases, training, tmp / f"{model}-{tag}-{i}.mem")
                for i, cases in enumerate((a, b))]
        assert pair == ([1, 2] if model == "model" else [4, 3]), (model, tag, pair)
        frozen[tag] = pair

    test = inputs("cases")
    assert len(set(test)) == len(test) == 48
    assert {x[0] for x in test}.isdisjoint(x[0] for x in a + b)
    measured = {args: measure(report, args) for args in test}
    for tag, (ra, rb) in frozen.items():
        for fault, name in [("1", "A"), ("2", "B"), ("0", "both-open")]:
            group = [rows for args, rows in measured.items() if args[1] == fault]
            assert len(group) == 16
            totals = []
            for column in (3, 2):  # expanded nodes, then inspected world/action rows
                legacy, plain, after_a, after_b = [
                    sum(rows[k][column] for rows in group) for k in (20, 0, ra, rb)]
                if fault == "1":
                    assert after_a < plain < after_b
                elif fault == "2":
                    assert after_b < plain < after_a
                else:
                    assert after_a == plain == after_b
                totals.extend((legacy, plain, after_a, after_b))
            # Ranking itself takes work even when no branch can be pruned.
            ranked = [sum(rows[k][7] for rows in group) for k in (ra, rb)]
            writer.writerow([model, tag, name, len(group), ra, rb, *totals, *ranked])


def main():
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["model", "version", "fault", "cases", "recipe_A", "recipe_B",
                     *[metric + "_" + arm for metric in ("expanded", "inspected")
                       for arm in ("legacy", "plain", "A", "B")], "ranked_A", "ranked_B"])
    with tempfile.TemporaryDirectory(prefix="gb-reversal-") as temp:
        for model in ("model", "width"):
            check(model, Path(temp), writer)


if __name__ == "__main__":
    main()
