"""Compare local releases using original round medians and measured file bytes."""
import json
from pathlib import Path
from statistics import geometric_mean, median

from candidate_score import OLD, NEW, calibration, evaluate, score, transfer
from project import aggregate, costs

path = Path(__file__).resolve().parents[1] / "evidence" / "upgrade"
data = json.loads((path/"paired.json").read_text())
sizes = {}
for line in (path/"smoke.log").read_text().splitlines():
    if line.startswith(("old ", "new ")):
        version, item, size = line.split()
        sizes[version, item] = int(size)
deltas = [sizes["new", item]-sizes["old", item] for item in ("app", "development")]
field, groups, anchor = calibration()
evaluate(data, field, groups, anchor, deltas)
parts = [aggregate(data, groups, k) for k in (OLD, NEW)]
def timed_costs(axes):
    return costs(axes[:5])[3]
for ident, row in zip((OLD, NEW), parts):
    print(f"{ident}: peak {timed_costs(row):.4f} ms")
print("Peak ratio %.4fx" % (timed_costs(parts[0])/timed_costs(parts[1])))
base, candidate = parts
equal_start = [*candidate[:2], base[2], *candidate[3:]]
for label, shape in (("No change in startup", equal_start),
                     ("Only source + disk differ", [candidate[0], *base[1:]])):
    rank, total, tas, gap, _ = score(field, transfer(anchor, base, shape, deltas))
    print(f"{label}: #{rank} {total:.3f}, TAS {tas:.3f}, gap {gap:+.3f}")
runs = {name: sorted((r for r in data["runs"] if r["fighter"] == name), key=lambda r:r["round"])
        for name in (OLD, NEW)}
print("Job                old ms    new ms  ratio    paired geometric ratio")
for job in (j for group in groups for j in group):
    x, y = [[r["jobs"][job][0]/1e6 for r in runs[name]] for name in (OLD, NEW)]
    paired = geometric_mean(a/b for a,b in zip(x,y,strict=True))
    print(f"{job:16} {median(x):8.4f} {median(y):8.4f}  {median(x)/median(y):.3f}    {paired:.3f}")
