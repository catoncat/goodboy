"""Compare every printed count against direct enumeration of distinct classes."""
import itertools
import random
import subprocess
import sys
from pathlib import Path

M = 2**32 - 1
source = Path(__file__).with_name("mentors.boy")
classes = []
commands = []
states = [()]
expected = [0]


def edit(op, *args):
    if op == "+":
        classes.append(args[0])
    elif op == "=":
        classes[args[0]] = args[1]
    elif op == "-" and classes:
        classes.pop()
    commands.append(" ".join(map(str, (op,) + args)))
    states.append(tuple(classes))
    # No prefix products or diagonal corrections. Roles are ordered by job.
    count = sum(new * classes[i] * (classes[j] + 1)
                for k, new in enumerate(classes)
                for i in range(k) for j in range(k) if i != j)
    expected.append(count & M)


def drain():
    while classes:
        edit("-")
    edit("-")


# Anchor the oracle and exercise the intermediate state of a two-edit swap.
edit("-")
edit("+", 2)
edit("+", 2)
edit("+", 3)
edit("+", 1)
edit("-")
edit("=", 1, 3)
edit("=", 2, 2)
edit("=", 1, 0)
edit("=", 2, 3)
edit("=", 0, M)
edit("=", 1, 1)
edit("=", 2, 1)
edit("=", 1, M)
assert expected == [0, 0, 0, 0, 36, 82, 36, 51, 34, 4, 6,
                    4294967293, 4294967290, 4294967294, 0]
edit("+", 1)  # A wrapped zero may still conceal a nonempty prefix.
edit("=", 0, 2)
edit("-")     # Keep the correction.
edit("+", 3)
drain()

# Every length-four history over this alphabet, all one-position changes.
alphabet = (0, 1, 2, M)
for row in itertools.product(alphabet, repeat=4):
    for size in row:
        edit("+", size)
    for i, original in enumerate(row):
        for size in alphabet:
            edit("=", i, size)
            edit("=", i, original)
    drain()

# Cross powers of two, shrink and reuse slots, with full-width corrections.
rng = random.Random(551907)
edges = (0, 1, 2, 65535, 65536, 2**31, M-1, M)
for i in range(33):
    edit("+", edges[i % len(edges)])
for n in (33, 32, 31, 17, 16, 15, 9, 8, 7):
    while len(classes) > n:
        edit("-")
    for i in (0, n // 2, n - 1):
        edit("=", i, rng.getrandbits(32))
for _ in range(480):
    roll = rng.randrange(10)
    value = rng.choice(edges) if rng.randrange(2) else rng.getrandbits(32)
    if not classes or (roll < 3 and len(classes) < 19):
        edit("+", value)
    elif roll < 6:
        edit("-")
    else:
        edit("=", rng.randrange(len(classes)), value)
drain()

data = "\n".join(commands) + "\n"
print(f"{len(commands)} edits, max length {max(map(len, states))}", flush=True)
for mode in ("default", "tree", "batch"):
    flags = [] if mode == "default" else ["--history=" + mode]
    run = subprocess.run([sys.argv[1], "run", "--explain", *flags, str(source)],
                         input=data, text=True, capture_output=True, timeout=30)
    print(f"[{mode}] {run.stderr.rstrip()}", flush=True)
    if run.returncode:
        sys.exit(f"{mode} exited {run.returncode} after {len(run.stdout.splitlines())} readings")
    rows = run.stdout.splitlines()
    for step, want in enumerate(expected):
        got = rows[step] if step < len(rows) else "<missing>"
        if got != str(want):
            action = commands[step - 1] if step else "<initial>"
            sys.exit(f"{mode} step {step} ({action}), classes={states[step]}, "
                     f"expected {want}, got {got}")
    if len(rows) != len(expected):
        sys.exit(f"{mode} printed {len(rows)} lines, expected {len(expected)}")
    marker = "batch replay" if mode == "batch" else "ordered point updates"
    if marker not in run.stderr or (mode != "batch" and "batch replay" in run.stderr):
        sys.exit(f"{mode} did not confirm {marker!r}")
    print(f"{mode} OK, {len(rows)} readings", flush=True)
