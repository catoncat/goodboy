"""Replay the original course and 32 permutations using only the frozen learner."""
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

FILES = {
    "tools/experience43/questions/ask.boy": "87ca0dae7cdc55b24f9b93654014a710a9aa237e560ac84f7765ad73289872d4",
    "tools/experience43/questions/queue.boy": "1c0194adb27087be64a7d0f4f26da53c3116136a7a97840d7b1b16d269538d18",
    "tests/experience43/course.txt": "3bd1a7ee849527706407a1bad61c2572a3aef89a7e2fbbbfd7e64f898e79247a",
    "tests/experience43/exam-c.txt": "8d4ddd741b592bfe82538eb0dcde5dc83071adbf680df1f43d7594cedc8748a5",
    "tests/experience43/exam-d.txt": "eeca1f1abf79ec4b71abf38b879954a70e847e939c13f693552b4b3447532dab",
    "tests/experience43/verified.txt": "d37003177f563dc56ffe24ae0dfc38836544ce6bbbfb69c88cd6a9ebf8e97fb6",
}
CAPS = (50_000, 2_000_000)
SNAPSHOTS = (0, 10, 50, 100)


def encode(lines):
    return ("\n".join(lines) + "\n").encode("ascii")


def invoke(exe, code, cap, lines):
    raw = subprocess.check_output([exe, str(code), str(cap)], input=encode(lines), timeout=30)
    rows = [row.split() for row in raw.decode("ascii").splitlines()]
    if len(rows) != len(lines):
        raise ValueError("output row count mismatch")
    return rows


def grade(rows, expected, cap):
    solved = set()
    reads = 0
    for i, (result, want) in enumerate(zip(rows, expected)):
        word, count, _, _ = result
        if not 0 <= int(count) <= cap:
            raise ValueError(f"query cap exceeded on {i+1}")
        reads += int(count)
        if word == "?":
            continue
        if word != want:
            raise ValueError(f"wrong answer on {i+1}: {word} vs {want}")
        solved.add(i)
    return solved, reads


def run(root, out):
    files = {}
    for path, digest in FILES.items():
        data = (root / path).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"frozen file changed: {path}")
        files[Path(path).name] = data.decode("utf-8").splitlines()
    course = files["course.txt"]
    exam = files["exam-c.txt"] + files["exam-d.txt"]
    answers = files["verified.txt"]
    if (len(course), len(exam), len(answers)) != (100, 58, 58) or "?" in answers:
        raise ValueError("wrong frozen data")
    records = []
    with TemporaryDirectory(dir=out) as temp:
        exe = Path(temp) / "ask"
        subprocess.run([root / "build/goodboy", "release", exe,
                        *(root / name for name in FILES if name.endswith(".boy"))],
                       cwd=temp, check=True, timeout=60)
        for seed in range(33):
            # Use a deterministic random key per ordinal, without consulting its content.
            order = list(range(len(course)))
            if seed:
                order.sort(key=lambda i: sha256(f"order43/{seed}/{i}".encode()).digest())
            lessons = [course[i] for i in order]
            training = invoke(exe, "train", CAPS[-1], lessons)
            if any(len(record) != 7 for record in training):
                raise ValueError("invalid course trace")
            for cap in CAPS:
                for n in SNAPSHOTS:
                    code = int(training[n-1][0]) if n else 0
                    # Each exam starts from a separate process. Only code survives training.
                    results = invoke(exe, code, cap, exam)
                    solved, reads = grade(results, answers, cap)
                    if not n:
                        cold = solved
                    records.append(dict(seed=seed, seen=n, cap=cap, memory=code,
                                        training_reads=sum(int(row[1]) for row in training[:n]),
                                        correct=len(solved), unknown=len(exam)-len(solved),
                                        gain=len(solved-cold), lost=len(cold-solved), reads=reads,
                                        c_correct=sum(i<32 for i in solved),
                                        d_correct=sum(i>=32 for i in solved)))
    with (out / "order.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return records


def summary(records):
    def sample(budget, n, column):
        return [r[column] for r in records if r["cap"] == budget and r["seen"] == n and r["seed"]]

    for cap in CAPS:
        print("cap", cap, "32 permutations excluding original")
        for n in SNAPSHOTS:
            correct = sample(cap, n, "correct")
            reads = sample(cap, n, "reads")
            print(n, "distinct policies", len(set(sample(cap, n, "memory"))),
                  "correct min/median/max", min(correct), median(correct), max(correct),
                  "mean", sum(correct)/len(correct), "median reads", median(reads))
        for n in (10, 50):
            for key in ("correct", "reads"):
                pairs = zip(sample(cap, n, key), sample(cap, 100, key))
                signs = [(a > b) - (a < b) for a, b in pairs]
                print(n, key, "less/equal/more than 100", *(signs.count(i) for i in (-1, 0, 1)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -B order.py ROOT OUT")
    root, out = map(lambda s: Path(s).resolve(), sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    summary(run(root, out))
