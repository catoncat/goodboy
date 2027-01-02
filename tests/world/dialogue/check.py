"""Run both sides as isolated executables. Exhaust small asymmetric games."""
import io
import itertools
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from judge import optimum, read_tables, score

HERE = Path(__file__).resolve().parent


def check(gb, tmp):
    def build(src):
        dest = tmp/src.stem
        subprocess.run([gb, 'release', dest, src], check=True)
        return dest

    def run(*cmd, src=''):
        return subprocess.check_output(list(map(str, cmd)), input=src, text=True)

    def header(text):
        values = text.splitlines()[0].split()
        assert values[0] == '#' and len(values) == 5
        return tuple(map(int, values[1:]))

    learn = build(HERE.parents[2]/'examples/signals.boy')
    for n, name in [(3, 'three'), (4, 'four')]:
        src = (HERE/f'{name}.in').read_text()
        text = run(learn, src=src)
        a, b = read_tables(n, io.StringIO(text))
        earned, bound, exact, steps = header(text)
        assert exact == 1 and bound == n*n and earned == score(a, b) == optimum(n)
        assert header(run(learn, n, src=src))[2:] == (0, n)
        for role in ['sender', 'receiver']:
            (tmp/f'{role}.boy').write_text(run(learn, 2000000, role, src=src))
        left = build(tmp/'sender.boy')
        right = build(tmp/'receiver.boy')
        first = [int(run(left, i)) for i in range(n)]
        after = [[int(run(left, i, reply)) for reply in range(2)] for i in range(n)]
        respond = [[tuple(map(int, run(right, j, msg).split())) for msg in range(2)] for j in range(n)]
        wins = 0
        for i in range(n):
            assert first[i] == a[i][0] and tuple(after[i]) == tuple(a[i][1])
            for j in range(n):
                assert tuple(respond[j]) == b[j]
                reply, y = respond[j][first[i]]
                wins += after[i][reply] == y
        assert wins == earned
        print(f'{n} slots: {wins}/{n*n}, proved optimal, {steps} sender extensions')

    # A different oracle enumerates both receiver columns, then selects
    # each sender's best local row. The objective need not reward meetings.
    rng = random.Random(71693)
    for trial in range(30):
        n, m = rng.randint(1, 4), rng.randint(1, 3)
        left = [rng.randint(1, 7) for _ in range(n)]
        right = [rng.randint(1, 3) for _ in range(m)]
        rows = [f'{n} {m} 3 2', ' '.join(map(str, left)), ' '.join(map(str, right))]
        vals = {k: rng.randrange(13) for k in itertools.product(range(n), range(m), range(3), range(2))}
        rows += [' '.join(map(str, (*k, v))) for k, v in vals.items()]
        result = run(learn, src='\n'.join(rows)+'\n')
        gain, ceiling, exact, _ = header(result)
        options = [[(r, y) for y in range(2) if mask >> y & 1 for r in range(2)] for mask in right]
        profiles = []
        for column in itertools.product(*options):
            profiles.append([
                sum(max(sum(vals[i, j, x, y] for j, (b, y) in enumerate(column) if b == reply)
                        for x in range(3) if mask >> x & 1) for reply in range(2))
                for i, mask in enumerate(left)])
        best = max(sum(map(max, a, b)) for a, b in itertools.product(profiles, repeat=2))
        assert exact == 1 and gain == best <= ceiling
        sender, receiver = {}, {}
        for row in result.splitlines()[1:]:
            tag, k, *args = row.split()
            (sender if tag == 'A' else receiver)[int(k)] = list(map(int, args))
        actual = 0
        for i, j in itertools.product(range(n), range(m)):
            msg = sender[i][0]
            assert msg in (0, 1)
            bit, y = receiver[j][2*msg:2*msg+2]
            assert bit in (0, 1)
            x = sender[i][1+bit]
            assert left[i] >> x & 1 and right[j] >> y & 1
            actual += vals[i, j, x, y]
        assert gain == actual
    print('30 small weighted games matched receiver enumeration.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        check(sys.argv[1], Path(tmp))
