"""Post hoc course-family removals. Usage: python3 -B families.py ROOT OUT"""
import csv
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

CAPS = (50_000, 2_000_000)
FIXED = {
    'course': '3bd1a7ee849527706407a1bad61c2572a3aef89a7e2fbbbfd7e64f898e79247a',
    'exam-c': '8d4ddd741b592bfe82538eb0dcde5dc83071adbf680df1f43d7594cedc8748a5',
    'exam-d': 'eeca1f1abf79ec4b71abf38b879954a70e847e939c13f693552b4b3447532dab',
    'verified': 'd37003177f563dc56ffe24ae0dfc38836544ce6bbbfb69c88cd6a9ebf8e97fb6',
}


def inputs(root):
    for line in (root/'evidence/experience43/questions/FROZEN.sha256').read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, name
    texts = {}
    for name, digest in FIXED.items():
        raw = (root/f'tests/experience43/{name}.txt').read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest, name
        texts[name] = raw.decode('ascii').splitlines()
    return texts


def solve(exe, policy, cap, tasks):
    raw = subprocess.check_output([exe, str(policy), str(cap)], text=True, timeout=30,
                                  input=''.join(line+'\n' for line in tasks))
    records = [line.split() for line in raw.splitlines()]
    assert len(records) == len(tasks)
    return records


def run(root, exe):
    texts = inputs(root)
    course = texts['course']
    exam = texts['exam-c'] + texts['exam-d']
    truth = texts['verified']
    assert len(course) == 100 and len(exam) == len(truth) == 58 and '?' not in truth
    # Keep the judge in a separate process. The learner never sees the answers.
    reference = subprocess.check_output(
        [sys.executable, '-B', root/'tests/experience43/judge.py'],
        input='\n'.join(course + exam)+'\n', text=True, timeout=60).splitlines()
    assert reference[100:] == truth and '?' not in reference[:100]
    source = root/'tools/experience43/questions'
    subprocess.run([root/'build/goodboy', 'release', exe, source/'ask.boy',
                    source/'queue.boy'], check=True, timeout=60)
    rows, empty = [], {}
    for mask in range(32):
        families = [f for f in range(5) if (mask >> f) & 1]
        # course_independent/make.py rotates family f = (round + seat) % 5.
        keep = [i for i in range(100) if (i // 5 + i % 5) % 5 in families]
        assert len(keep) == 20 * len(families)
        trained = solve(exe, 'train', CAPS[1], [course[i] for i in keep])
        for index, record in zip(keep, trained):
            assert len(record) == 7 and record[3] in ('?', reference[index])
            assert 0 <= int(record[4]) <= CAPS[1]
        code = int(trained[-1][0]) if trained else 0
        work = sum(int(r[1]) for r in trained)
        for cap in CAPS:
            answers = solve(exe, code, cap, exam)
            solved = set()
            for i, ((word, reads, tries, calls), oracle) in enumerate(zip(answers, truth)):
                assert word in ('?', oracle) and 0 <= int(reads) <= cap
                if word != '?':
                    solved.add(i)
            if mask == 0:
                empty[cap] = solved
            def labels(indices):
                return ' '.join(('C'+str(x+1) if x < 32 else 'D'+str(x-31))
                                for x in sorted(indices))
            rows.append(dict(mask=mask, families=''.join('ABCDE'[f] for f in families) or '-',
                             lessons=len(keep), train_reads=work,
                             uniform_lessons=sum(r[2] == "0" for r in trained), code=code,
                             uniform=code % 81, uneven=code // 81, cap=cap,
                             first_word=answers[0][0], first_reads=answers[0][1],
                             first_tries=answers[0][2], correct=len(solved),
                             gained=labels(solved - empty[cap]), lost=labels(empty[cap] - solved),
                             exam_reads=sum(int(a[1]) for a in answers)))
    return rows


def main():
    if len(sys.argv) != 3 or not __debug__:
        raise SystemExit('python3 -B families.py ROOT OUT')
    root, out = (Path(name).resolve() for name in sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        results = run(root, Path(tmp)/'ask')
    with (out/'families.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print('32 course subsets, 2 budgets each, all 3712 test decisions checked')
    by_mask = {r['mask']: r for r in results if r['cap'] == CAPS[0]}
    for j, name in enumerate('ABCDE'):
        bit = 1 << j
        delta = [by_mask[m | bit]['correct'] - by_mask[m]['correct']
                 for m in by_mask if not m & bit]
        print(name, 'uniform lessons', by_mask[bit]['uniform_lessons'],
              'wins/ties/losses', sum(x > 0 for x in delta), delta.count(0),
              sum(x < 0 for x in delta), 'min/max gain', min(delta), max(delta))


if __name__ == '__main__':
    main()
