"""Find a small reusable experiment, using no observations of the instrument."""
from itertools import combinations
def design():
    for q in range(2048):
        if q.bit_count()!=6:continue
        rows=[0]+[((q<<i)|(q>>(11-i))) & 2047 for i in range(11)]
        if any(len({x&m for x in rows})<8 for m in range(2048) if m.bit_count()==3):continue
        for triple in combinations(rows[1:],3):
            labels=[sum(((x>>i)&1)<<j for j,x in enumerate(triple))for i in range(11)]
            if len(set(labels))<8:continue
            a=[0,*triple]+[x for x in rows[1:] if x not in triple]
            plan=bytes(sum(((x>>labels.index(i))&1)<<i for i in range(8))for x in a)
            assert all(len({x&m for x in plan})==8 for m in range(256) if m.bit_count()==3)
            assert all(len({v for x in plan for v in (x,x^(1<<i))})==24 for i in range(8))
            return plan
    raise ValueError('no balanced prefix')
if __name__=='__main__':print(design().hex())
