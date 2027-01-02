"""Summarize a probe CSV. A ratio above 1 favors counting sort."""
import csv
import statistics
import sys
from collections import defaultdict

groups = defaultdict(list)
for row in csv.DictReader(sys.stdin):
    groups[row["n"], row["span"], row["layout"]].append(row)

print("      n    span  layout       base µs    auto µs    radix µs    count µs   radix/count   base/auto")
for key, rows in groups.items():
    b, a, r, c = [statistics.median(float(row[k]) for row in rows)
               for k in ("range_us", "auto_us", "radix_us", "count_us")]
    ratio = statistics.median(float(row["radix_us"]) / float(row["count_us"]) for row in rows)
    speed = statistics.median(float(row["range_us"]) / float(row["auto_us"]) for row in rows)
    print(f"{key[0]:>7} {key[1]:>7}  {key[2]:<10} {b:9.2f} {a:10.2f} {r:11.2f} {c:11.2f} {ratio:12.2f} {speed:11.2f}")
