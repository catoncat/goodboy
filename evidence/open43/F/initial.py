# v0: greedy variable suppression from collisions, then nearest neighbor.
def learn(ask, emit):
    obs = {}
    for i in range(96):
        if i % 8 == 0:
            mask = 255
            for b in range(8):
                m = mask ^ (1<<b)
                if len({(x&m,y) for x,y in obs.items()}) == len({x&m for x in obs}):
                    mask = m
            pool = {x&mask for x in obs}
        x = max((j for j in range(256) if j not in obs),key=lambda j: (j&mask not in pool,((j*149+83)^((j*149+83)>>3))&255))
        obs[x] = ask(x)
        pool.add(x&mask)
        if i in (23,47,95):
            t = bytes(obs[min(obs,key=lambda x: ((x^j)&mask).bit_count())] for j in range(256))
            t = bytes(obs.get(x,y) for x,y in enumerate(t))
            emit(t, len(pool)==1<<mask.bit_count() and all(t[j]==t[j&mask] for j in range(256)) and len(obs)>=4*len(pool), '消去未见冲突的开关，按最近点补全，冲突后重选。')
