"""Cross-check certificate soundness on the complete two-state/two-action domain."""
from itertools import product
from check import discover, replay


def tables():
    for digits in product(range(2),repeat=4):
        for targets in product(range(3),repeat=2):
            yield '2 2 '+' '.join(map(str,(*digits,*targets)))


def equal(a,b):
    # Unlike the certificate, track all four starts and check agreement
    # directly. State 0 or 1 is looked up locally in each raw table.
    a,b=[list(map(int,line.split()[2:])) for line in (a,b)]
    pending=[(0,1,0,1)]
    seen=set()
    while pending:
        s=pending.pop()
        if s in seen:
            continue
        seen.add(s)
        if all(t==2 or t==x for t,x in zip(a[4:],s[:2])) != all(
           t==2 or t==x for t,x in zip(b[4:],s[2:])):
            return False
        for i in (0,2):
            pending.append((a[i+s[0]],a[i+s[1]],b[i+s[2]],b[i+s[3]]))
    return True


if __name__=='__main__':
    total=truth=certified=0
    for a,b in product(tables(),repeat=2):
        total+=1
        eq=equal(a,b)
        truth+=eq
        proof,_=discover(a,b)
        if proof is not None:
            replay(a,b,proof)
            certified+=1
            if not eq:
                raise AssertionError((a,b,proof))
    print(f'{total} ordered pairs, {truth} equal, {certified} certified, '
          f'{truth-certified} equal but inconclusive, no false equality')
    a='2 2 0 1 1 0 0 2'
    b='2 2 0 1 1 0 1 2'
    try:
        replay(a,b,dict(swap=False,forward=[0],backward=[[0]]))
    except ValueError as e:
        print('Tampered certificate rejected:',e)
    else:
        raise AssertionError('accepted a false implication')
