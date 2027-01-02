"""Baseline. Smallest consistent switch subset, then sample its missing cells."""
ORDER = sorted(range(256), key=int.bit_count)

def learn(ask,emit):
    seen={}
    for i in range(1,97):
        for m in ORDER:
            f={x&m:y for x,y in seen.items()}
            if all(f[x&m]==y for x,y in seen.items()):
                break
        x=max((x for x in ORDER if x not in seen),
              key=lambda x: ((x&m) not in f, min(((x^t).bit_count() for t in seen),default=0)))
        seen[x]=ask(x)
        if i in (24,48,96):
            for m in ORDER:
                f={x&m:y for x,y in seen.items()}
                if all(f[x&m]==y for x,y in seen.items()):
                    break
            use=len(f)==1<<m.bit_count()
            emit(bytes(f.get(x&m,0) for x in range(256)),use,"projection %02x, %d observed groups"%(m,len(f)))
