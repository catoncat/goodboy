"""Fresh receiver. Only sparse real public transitions and fresh randomness enter stdin."""
import sys,random,json
def reconstruct(fragments,seed):
    rng=random.Random(seed)
    # Each fragment constrains two experiments but contains no position
    # in the parent's schedule. Infer the neighboring point from the gesture.
    proposed=[]
    for j in range(8):
        points=[]
        records=fragments.copy()
        rng.shuffle(records)
        for x,before,action,after in records:
            if j and rng.random()<j/16*(0.5 if before!=after else 1.5):continue
            pair=[x,x^action]
            if rng.randrange(2):pair.reverse()
            for p in pair:
                if p not in points:points.append(p)
        while len(points)<24:
            p=rng.randrange(256)
            if p not in points:points.append(p)
        # It must generate an actual new trace; no inherited cursor or rule.
        proposed.append([x^y for x,y in zip([0]+points,points)])
    return proposed
if __name__=='__main__':
    f,seed=json.loads(sys.stdin.read())
    print(json.dumps(reconstruct(f,seed)))
