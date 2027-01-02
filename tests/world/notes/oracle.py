"""Generate one trace and expected full notes independently of both executables."""
from random import Random
from subprocess import run
import sys

M = 2**32 - 1
empty = (0,) * 8
rng = Random(0xBB617)
pick = rng.choice
ops, want, books = [], [], {}
accepted = rejected = queries = 0

def emit(*args, result=None):
    ops.append(" ".join(map(str, args)))
    if result is not None:
        want.append((len(ops), " ".join(map(str, result))))

def init(S, C):
    books[0] = (S, C, [])
    emit(0, 0, S, C)

def put(i, w, k, v, d, h, s, r):
    global accepted, rejected
    S, C, log = books[i]
    ok = w < S and s and len(log) < C and (not log or h >= log[-1][5])
    if ok:
        log.append((len(log)+1, w, k, v, d, h, s, r))
        accepted += 1
    else:
        rejected += 1
    emit(1, i, w, k, v, d, h, s, r, result=(len(log) if ok else 0, len(log)))

def ask(i, w, k, t, h, r, hide):
    global queries
    visible = (a for a in books[i][2] if (a[1], a[2], a[7]) == (w, k, r)
               and a[4] <= t and a[5] <= h and a[6] != hide)
    answer = max(visible, key=lambda a: (a[4], a[0]), default=empty)
    emit(3, i, w, k, t, h, r, hide, result=answer)
    if not hide:
        emit(2, i, w, k, t, h, r, result=answer)
    queries += 1 + (not hide)

def audit(i):
    S, C, log = books[i]
    for j, a in enumerate(log):
        emit(4, i, j, result=a)
    if len(log) < C:
        emit(4, i, len(log), result=empty)

# One bucket, same dates, tied sources, concealed winner and a date in the future.
for size in [7, 32]:
    init(M, size)
    for j, (d, h, s, r) in enumerate([(0,0,3,0), (9,1,7,0), (9,1,5,0),
                                      (9,1,5,0), (M,1,M,1), (8,2,M,0), (6,M,5,0)]):
        put(0, M-1, M, j, d, h, s, r)
    for t in [0, 6, 8, 9, M]:
        for h in [0, 1, 2, M]:
            for hide in [0, 3, 5, 7, M]:
                for r in [0, 1]:
                    ask(0, M-1, M, t, h, r, hide)
    audit(0)

for S, C in [(0,5), (7,0), (1,1), (3,7), (97,61), (M,149), (5,318), (1,503)]:
    init(S, C)
    keys = [0, M, M-2, 65536, 1, 2147483651, rng.getrandbits(32)]
    people = [0, max(0,S-1), S//2]
    emit(6, 0, 1)
    books[1] = books[0]
    for j in range(C*2+12):
        if j == C//2:
            emit(5, 1, 2)
            books[2] = (S, C, list(books[0][2]))
            emit(6, 2, 3)
            books[3] = books[2]
        i = rng.randrange(2 if j < C//2 else 4)
        log = books[i][2]
        last = log[-1][5] if log else 0
        h = min(M, last + pick([0, 0, 1, 2, 3, 65539]))
        if j % 13 == 8: h = max(0, last-1)
        if j > C*2: h = M
        w, k, r = pick(people), pick(keys), rng.randrange(2)
        if j % 3 == 1: w, k, r = people[-1], keys[-1], 1
        d = pick([0, 1, h, M, 33, 33, rng.getrandbits(32), max(0,h-2)])
        put(i, S if j % 23 == 6 else w, k, rng.getrandbits(32), d, h,
            0 if j % 17 == 3 else pick([1,1,2,3,M]), r)
        for b in [i, i^1, rng.randrange(2 if j < C//2 else 4)]:
            a = pick(books[b][2]) if books[b][2] else empty
            t = pick([0, 33, M, a[4], max(0,a[4]-1), d, rng.getrandbits(32)])
            q = pick([M, a[5], max(0,a[5]-1), last, h])
            ask(b, a[1], a[2], t, q, a[7], pick([0,0,0,1,a[6],M]))
        ask(i, w, k, M, M, r, 0)
        ask(i, pick(people+[S]), pick(keys), d, h, 1-r, 0)
    audit(0)
    audit(2)

# Force many different keys into one bucket. Only input generation needs
# to know the hash. The oracle still filters by the full tuple.
init(1, 255)
collisions = []
for key in range(10000):
    h = key * 2246822519 & M
    h = (h ^ (h >> 16)) * 2146121005 & M
    if (h ^ (h >> 15)) % 32 == 0:
        collisions.append(key)
        if len(collisions) == 86: break
assert len(collisions) == 86
for j in range(255):
    put(0, 0, collisions[j%85], j, pick([0, M, 17]), j//5, 1+j%3, 0)
for k in collisions:
    for h in [0, 16, M]:
        for hidden in [0, 1, 2, 3]:
            ask(0, 0, k, M, h, 0, hidden)
audit(0)

# Exercise link values that cross the 16-bit boundary.
for C in [65535, 65536, 65541]:
    init(M, C)
    emit(7, 0, C-2, result=(C-2,))
    for j in [C-3, C-24, C-45]:
        emit(4, 0, j, result=(j+1,j%3,j%7,j,j,j,j+1,0))
    j = C-3
    emit(3, 0, j%3, j%7, M, M, 0, j+1, result=(j-20,j%3,j%7,j-21,j-21,j-21,j-20,0))
    for k in [C-1, C]:
        emit(1, 0, 9, M, k, 0, M, 8, 1, result=(k,k))
    emit(2, 0, 9, M, 0, M, 1, result=(C,9,M,C,0,M,8,1))
    emit(1, 0, 9, M, 8, 8, M, 8, 1, result=(0,C))

trace = "\n".join(ops)+"\n"
print(f"seed=0xBB617 operations={len(ops)} results={len(want)} "
      f"small writes={accepted} rejected={rejected} reads={queries}", flush=True)
for exe in sys.argv[1:]:
    got = run([exe], input=trace, text=True, stdout=-1, check=True).stdout.splitlines()
    assert len(got) == len(want), (exe, len(got), len(want))
    for (j, expected), line in zip(want, got):
        if expected != line:
            sys.exit(f"{exe} operation {j} ({ops[j-1]}): expected {expected}, got {line}")
    print(exe.split("/")[-1], "passed")
