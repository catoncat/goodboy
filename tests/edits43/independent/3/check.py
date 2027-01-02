"""Replay the same edits in two Goodboy modes against a full-page oracle."""
from collections import Counter
from itertools import product
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
pages = []
commands = []
expected = [0]


def edit(command):
    fields = command.split()
    if fields[0] == "+":
        pages.append(int(fields[1]))
    elif fields[0] == "=":
        pages[int(fields[1])] = int(fields[2])
    elif command == "-":
        if pages:
            pages.pop()
    else:
        raise ValueError(command)
    commands.append(command)
    # Remove blanks, then split the entire document at accepted pages.
    text = "".join("|" if score >= 80 else "x" for score in pages if score)
    expected.append(max(map(len, text.split("|"))))


def clear():
    while pages:
        edit("-")


def load(scores):
    clear()
    for score in scores:
        edit(f"+ {score}")


for line in (here / "bridge.in").read_text().splitlines():
    edit(line)
assert expected == [0, 0, 1, 2, 2, 2, 2, 2, 2, 3, 5, 6, 3, 2, 2, 2, 3, 2]

for prefix, after in [([32, 79, 0, 80], 2), ([80, 32, 79, 0], 3)]:
    load(prefix)
    edit("+ 25")
    assert expected[-2:] == [2, after]

# Every ternary history through length five, each position replaced by
# each class (including itself), then restored before trying the next edit.
classes = (0, 79, 80)
for size in range(6):
    for original in product(classes, repeat=size):
        load(original)
        for index, old in enumerate(original):
            for new in classes:
                edit(f"= {index} {new}")
                edit(f"= {index} {old}")

# One changed page can connect distant runs across many entirely blank blocks.
load([40] * 18 + [0] * 46 + [90] + [0] * 45 + [75] * 19)
for score in (0, 79, 80):
    edit(f"= 64 {score}")
assert expected[-4:] == [19, 37, 38, 19]

rng = random.Random(2917)
for _ in range(800):
    action = rng.randrange(4)
    score = rng.choice([0, 1, 79, 80, 100, rng.randrange(101)])
    if not pages or (action == 0 and len(pages) < 129):
        edit(f"+ {score}")
    elif action == 1:
        edit("-")
    else:
        edit(f"= {rng.randrange(len(pages))} {score}")
clear()
edit("-")

data = "\n".join(commands) + "\n"
counts = Counter(line[0] for line in commands)
print(f"{len(commands)} edits {dict(counts)}, {len(expected)} readings per mode", flush=True)
for mode, flags, method in [
    ("default", [], "ordered point updates"),
    ("batch", ["--history=batch"], "batch replay"),
]:
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        proc = subprocess.run(
            [sys.argv[1], "run", "--explain", *flags, str(here / "transcription.boy")],
            input=data, capture_output=True, text=True, env=dict(os.environ, TMPDIR=tmp)
        )
    print(proc.stderr, end="")
    if proc.returncode:
        raise SystemExit(f"{mode} exited {proc.returncode} after {len(proc.stdout.splitlines())} lines")
    readings = proc.stdout.splitlines()
    for step, (want, got) in enumerate(zip(expected, readings)):
        if got != str(want):
            command = commands[step - 1] if step else "(empty)"
            raise SystemExit(f"{mode} step {step}, {command!r}: expected {want}, got {got!r}")
    if len(readings) != len(expected):
        raise SystemExit(f"{mode}: expected {len(expected)} lines, got {len(readings)}")
    if not any("edit longest_manual:" in line and method in line for line in proc.stderr.splitlines()):
        raise SystemExit(f"{mode}: expected explanation containing {method!r}")
    print(f"{mode}: all readings matched Python", flush=True)
