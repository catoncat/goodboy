#!/usr/bin/env python3
"""Release both arms serially. Derive exact log entries from the written event table."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
gb = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root.parents[2] / 'build' / 'goodboy'
os.chdir(root)
lib = gb.with_name("world.boy")
bundle = lib.read_bytes()
arms = ["scan", "plain"]
base = [Path(name + ".boy").read_text() for name in arms]
slow = [base[0].replace("after 1u", "after 2u"),
        base[1].replace("1u, 1u, 1u, 1u, reply", "1u, 1u, 2u, 1u, reply")]
audit = [base[0].replace("private reply;", "private reply;\n    private last;")
                .replace("        again;", "        last[self] = target;\n        resume 0u after 2u;"),
         base[1].replace("clock_start(12u", "clock_start(16u")
                .replace("return Proposal(1u, 0u, 1u, 2u,",
                         "turn_write(t, 12u + self, target);\n            return Proposal(1u, 0u, 2u, 2u,")]

def tokens(src):
    return re.findall(r'"[^"]*"|\w+|->|==|&&|\|\||\S', src)

def edits(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j-1] + (x != y)))
    return row[-1]

def oracle(name):
    lines = []
    for line in Path("expected.in").read_text().splitlines():
        if not line.startswith((name + ", two trays ", name + ", one tray ")):
            continue
        pages = {1: 3, 3: 0 if "one tray" in line else 3}
        asleep = 0
        for tick, field in enumerate(re.split(r"  +", line)[1].split("|"), 1):
            events = field.replace("-", "").split()
            words = [tick, field.count("X"), field.count("P"), 2, 4 - len(events) - asleep]
            asleep = field.count({"audit": "S", "slow probe": "P"}.get(name, "!"))
            for action, actor, tray in events:
                i, j = int(actor), int(tray)
                if action == "X":
                    continue
                event = str(" PSR".index(action)) + actor + tray
                if action == "P":
                    event += f"/{8+i}=2"
                if action == "S":
                    pages[j] -= 1
                    event += f"/{j}={pages[j]}"
                    if name == "audit":
                        event += f"/{12+i}={j}"
                words.append(event)
            lines.append(" ".join(map(str, words + [pages[1], pages[3]])))
    assert len(lines) == 12
    return "\n".join(lines) + "\n"

print("Shared world.boy SHA256", hashlib.sha256(bundle).hexdigest())
print("policy      arm    nonblank  bytes  tokens  token edits from normal")
with TemporaryDirectory() as folder:
    tmp = Path(folder).resolve()
    os.environ["TMPDIR"] = str(tmp)
    exe = tmp / "run"
    for name, pair in [("normal", base), ("slow probe", slow), ("audit", audit)]:
        expected = oracle(name)
        for k, src in enumerate(pair):
            path = tmp / (arms[k] + ".boy")
            path.write_text(src)
            files = [path, "driver.boy"] + ([lib] if k else [])
            subprocess.run([gb, "release", exe, *files], check=True)
            assert lib.read_bytes() == bundle, "world library changed during the comparison"
            got = subprocess.check_output([exe], text=True)
            if got != expected:
                stem = name.replace(" ", "_") + "-" + arms[k]
                sys.exit("Unexpected trace in " + stem + "\nExpected\n" + expected + "Got\n" + got)
            count = sum(bool(line.strip()) for line in src.splitlines())
            print(f"{name:11} {arms[k]:6} {count:8} {len(src):6} {len(tokens(src)):7} "
                  f"{edits(tokens(base[k]), tokens(src)):8}")
    for k, src in enumerate(base):
        wrong = src.replace("reply[self] ==", "reply[target] ==").replace(
            "turn_read(t, 8u + self)", "turn_read(t, 8u + target)")
        assert wrong != src
        path = tmp / "wrong.boy"
        path.write_text(wrong)
        p = subprocess.run([gb, "check", path, "driver.boy", *([lib] if k else [])],
                           text=True, capture_output=True)
        if k == 0:
            assert p.returncode and "private field requires self" in p.stderr, p.stderr
        else:
            assert p.returncode == 0, p.stderr
    print("PASS  2 scenarios x 3 policies x 6 ticks per arm. Wrong private owner rejected only by scan.")
