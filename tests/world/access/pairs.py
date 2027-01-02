"""Run the planner from a common opening, then check the native survey against the log."""
from collections import defaultdict
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import delta

UNION = delta.ROOT / "examples/delta_union.boy"


def scheduled(day):
    old = delta.RULES.read_text()
    new = UNION.read_text()
    marker = "    seek "
    prefix, then = old.split(marker)
    now, later = new.split(marker)
    assert now == prefix and then.endswith("}\n") and 1 <= day <= 96
    return prefix + f"    before {day}u {{\n" + marker + then + marker + later


def inspect(exe, seed, days, radius, limit, day=1):
    raw = subprocess.check_output([exe, str(seed), "1", "40", "2", "1", str(day)], text=True)
    rows = defaultdict(dict)
    for line in raw.splitlines():
        if not line.startswith("B "):
            continue
        _, field, actor, gap, *reasons = line.split()
        i = int(actor)
        assert i not in rows[field] and int(gap) > 0
        rows[field][i] = (int(gap), reasons)
    # Every committed value is independently reconstructed by delta.replay.
    # Only test the columns visible in the observer.
    for name, pos in (("coin", 0), ("meals", 1), ("grain", 2), ("loaf", 3),
                      ("skill", 4), ("shifts", 5)):
        for i in rows[name]:
            assert all(d["people"][i][pos] == 0 for d in days[day-1:]), (name, i)
    for i, (gap, reasons) in rows["skill"].items():
        assert reasons == [f"Learn/{delta.SHIFTS+i}/2"] and gap == 1
        work_gap, cuts = rows["shifts"][i]
        peers = [(i+off) % 40 for off in range(-radius, radius+1) if off]
        assert work_gap == 1 and sorted(cuts) == sorted(
            f"{step}/{delta.FIELD+j}/1" for j in peers for step in ("Crew", "Reap", "Split"))
        assert all(j % 5 != 0 for j in peers)
    assert raw.splitlines()[-1].startswith("S ")
    return dict(radius=radius, limit=limit, blocked=sorted(rows["skill"]),
                workBlocked=sorted(rows["shifts"]),
                gaps=[v[0] for v in rows["skill"].values()],
                cuts=sum(len(r) for _, r in rows["shifts"].values()))


def variants(compiler, directory, original, base, seed=1):
    control = inspect(original, seed, base, 4, 180)
    yield "base", base, control
    for name, radius, limit, union in (("wide", 5, 180, 0), ("deep", 4, 1800, 0),
                                       ("wide-deep", 5, 1800, 0), ("union", 4, 180, 1),
                                       ("union-33", 4, 180, 33)):
        exe = Path(directory) / name
        path = exe.with_suffix(".boy")
        if union == 33:
            src = scheduled(union)
        else:
            src = (UNION if union else delta.RULES).read_text()
        path.write_text(src.replace("near 4u", f"near {radius}u")
                           .replace("limit 180u", f"limit {limit}u"))
        subprocess.run([compiler, "release", exe, path, delta.HOST], check=True)
        resume = None
        if union > 1:
            old = subprocess.check_output([original, str(seed), "1", "40", "2", "1",
                                           str(union), "pause"], text=True)
            resume = (union, old.splitlines()[-1] + "\n")
        days = delta.replay(exe, seed, limit=limit, radius=radius, union=union, resume=resume)
        assert days[:max(1, union)] == base[:max(1, union)]
        lens = inspect(exe, seed, days, radius, limit, union or 1)
        if name == "deep":
            assert lens["blocked"] == control["blocked"]
        if name in ("wide", "wide-deep", "union"):
            assert not lens["blocked"] and not lens["workBlocked"]
        yield name, days, lens


if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    cc = sys.argv[1] if len(sys.argv) > 1 else delta.ROOT / "build/goodboy"
    with tempfile.TemporaryDirectory() as tmp:
        old = delta.build(cc, tmp)
        base = delta.replay(old)
        print("variant blocked owners_trained meals clips")
        for name, days, lens in variants(cc, tmp, old, base):
            trained = sum(p[4] for p in days[-1]["people"][::5])
            meals, _, _, _, clipped, *_ = delta.measures(days)
            print(name, len(lens["blocked"]), trained, meals, clipped, flush=True)
            if name == "base":
                assert lens["blocked"] == list(range(0, 40, 5)) and lens["cuts"] == 192
            if name == "wide-deep":
                assert trained == 8 and clipped == 0
            if name == "union-33":
                assert any(a[1] == "Deliver" for d in days[33:] for a in d["actions"])
