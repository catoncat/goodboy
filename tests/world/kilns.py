"""Read a full Kiln Club trace. Rebuild the ledger from payers and reserved kilns."""
from sys import stdin

N = 24
people = range(N)
distance = lambda i, j: min(abs(i-j), N-abs(i-j))
def letters(s):
    return [-1 if x == '.' else ord(x)-65 for x in s]

def replay(run):
    credit = [(i+2) % 3 for i in people]
    hours = [i % 2 for i in people]
    regular, busy = [-1]*N, [-1]*N
    due, orders, history = {}, [], []
    done = crossings = switches = preempted = 0
    for day in range(97):
        label, tick, friends, shifts, leases, cash, count, actions = next(stdin).split()
        at = (run, day)
        assert label == run and int(tick) == day, at
        paid, observed = letters(cash), letters(leases)
        assert len(paid) == len(observed) == N and sum(paid) == N and min(paid) >= 0, at
        if run in ('miss', 'both') and day in (1, 2):
            busy[0] = 0 if day == 1 else -1
        free = {i for i in people if busy[i] < 0}
        can = {(i,j) for i in free for j in free if credit[i] and 0 < distance(i,j) <= 3
               and (hours[i] == hours[j] or (run in ('open', 'miss') and regular[i] == j))}
        starts = {(i, observed[i]) for i in people if paid[i] < credit[i]}
        assert starts <= can and len(set().union(*starts)) == 2*len(starts), (at, starts, can)
        for i,j in starts:
            crossings += hours[i] != hours[j]
            credit[i] -= 1
            credit[j] += 1
            busy[i] = busy[j] = j
            due[day+2, i] = j
        commits = len(starts)
        for i in people:
            if (day,i) in due:
                j = due.pop((day,i))
                switches += day > 48 and regular[i] not in (-1,j)
                regular[i] = j
                hours[i] = (hours[j]+1) % 3
                busy[i] = busy[j] = -1
                done += 1
                commits += 1
            elif day and i in free and busy[i] < 0:
                if any(buyer == i for buyer,j in can):
                    assert any(k < i and (i,j) in can for k,h in starts for j in (k,h)), (at,i,can,starts)
                    preempted += 1
                else:
                    hours[i] = (hours[i]+1) % 3
                    commits += 1
        assert (credit, busy, regular, hours, done, commits) == (
            paid, observed, letters(friends), list(map(int, shifts)), int(count), int(actions)), at
        orders.append(starts)
        history.append((friends, shifts))
    early, late = (set().union(*part) for part in (orders[1:49], orders[49:]))
    assert len(orders[1]) > 1 and preempted and switches and late-early
    assert any(i % 3 == 1 for i,j in late)  # These buyers started penniless.
    assert (crossings == 0) == (run in ('rule', 'both'))
    print(f'{run}  {done} batches, {crossings} cross-shift starts, {len(late-early)} new pairs '
          f'and {switches} regular changes after night 48, {preempted} blocked turns')
    return history, orders, done

def compare(label, first, second):
    (a,x,total), (b,y,after) = first, second
    assert a[0] == b[0] and x[1] != y[1]
    gaps = [[sum(u != v for u,v in zip(s,t)) for s,t in zip(l,r)] for l,r in zip(a,b)]
    assert all(hosts and shifts for hosts, shifts in gaps[49:])
    changed = {i for t in range(49, 97) for i,j in x[t] ^ y[t] if distance(0,i) > 3}
    assert N//2 in changed
    print(f'{label}  {after-total:+d} batches, {gaps[-1][0]} different regulars, '
          f'{gaps[-1][1]} different shifts, {len(changed)} distant buyers changed late orders')

next(stdin)
normal, outage, strict, both = map(replay, ('open', 'miss', 'rule', 'both'))
assert not stdin.read().strip()
for left,right in ((normal,strict), (outage,both)):
    assert left[1][:4] == right[1][:4] and left[1][49:] != right[1][49:]
    assert left[0][-1][0] != right[0][-1][0]
compare('Closure with exceptions', normal, outage)
compare('Closure under strict hours', strict, both)
print('PASS  All 388 snapshots match the reconstructed ledger and shift rules.')
