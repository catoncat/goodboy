"""V0. Keep the smallest coordinate projections that agree with every reading."""
_ORDER = sorted(range(256), key=int.bit_count)
def learn(ask, emit):
    seen = {}
    tie = [(x * 157 + 91) & 255 for x in range(256)]
    for t in range(97):
        valid = []
        for m in _ORDER:
            if valid and m.bit_count() > valid[0][0].bit_count():
                break
            r = {}
            for x, y in seen.items():
                if r.setdefault(x & m, y) != y:
                    break
            else:
                valid.append((m, r))
        if t in (24,48,96):
            m, r = valid[0]
            default = max(range(4), key=list(seen.values()).count)
            tab = bytes(r.get(x & m, default) for x in range(256))
            use = len(valid) == 1 and len(r) == 1 << m.bit_count()
            emit(tab, use, f'最少开关集 0x{m:02x}，同样简短的解释 {len(valid)} 个。相同投影下读数不同即推翻。')
        if t == 96:
            return
        def score(x):
            values = [r.get(x & m, 4) for m,r in valid]
            return values.count(4) * 2 + len(set(values))
        x = max((x for x in tie if x not in seen),key=score)
        seen[x] = ask(x)
