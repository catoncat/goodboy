"""Summarize paired measurements from fusion.c, optionally checking official answers."""
from collections import defaultdict
import csv
import json
from statistics import median
import sys

groups = defaultdict(list)
for row in csv.DictReader(sys.stdin):
    groups[int(row["n"]), int(row["domain"]), int(row["reverse"])].append(row)
if len(sys.argv) > 1:
    with open(sys.argv[1]) as f:
        official = json.load(f)["answers"]["sort"]
    if [r["answer"] for r in groups[100000, 4096, 0]] != official:
        raise SystemExit("official sort answers differ")
    print(f"{len(official)} official answers matched")
print("      n   domain  reverse    order µs   compose µs   median speedup")
for (n, domain, reverse), rows in groups.items():
    a, b = [[float(row[k]) for row in rows] for k in ("order_us", "compose_us")]
    ratio = median(x / y for x, y in zip(a, b))
    print(f"{n:7}  {domain:7}  {reverse:7}  {median(a):10.2f}   {median(b):10.2f}  {ratio:13.2f}x")
