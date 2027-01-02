"""Check only generated inputs, without running any market actions."""

from family import make


def topology(assets):
    """Ignore the starting point and orientation of the ring."""
    return min(tuple(line[i:] + line[:i])
               for line in (assets, assets[::-1]) for i in range(40))


def access(assets):
    for i, (field, oven) in enumerate(assets):
        nearby = [assets[(i + d) % 40] for d in (-4, -3, -2, -1, 1, 2, 3, 4)]
        # A mixed holding must also have distinct trading partners.
        assert (field and not oven) or any(f for f, _ in nearby)
        assert (oven and not field) or any(o for _, o in nearby)


def check(seed):
    x, disruptions = make(seed)
    assert (x, disruptions) == make(seed)
    assert type(x) is list and len(x) == len({id(row) for row in x}) == 40
    for row in x:
        assert type(row) is list and len(row) == 5
        assert all(type(v) is int and 0 <= v <= cap
                   for v, cap in zip(row, (7, 1, 1, 2, 2)))
        if row[2]:
            assert row[4] > 0
    assert sum(r[0] for r in x) >= 40
    assert sum(r[3] for r in x) >= 7
    assert sum(r[4] for r in x) >= 7

    initial = [(r[1], r[2]) for r in x]
    access(initial)
    assert type(disruptions) is dict
    if seed <= 16:
        assert not disruptions
        return topology(initial)

    control = 13 + (seed - 17) % 4
    assert (x, {}) == make(control)
    assert set(disruptions) == {37, 49}
    current = initial.copy()
    for day, edits in sorted(disruptions.items()):
        assert type(day) is int and 1 <= day <= 96
        assert type(edits) is list and len(edits) == 1
        edit = edits[0]
        assert type(edit) is tuple and len(edit) == 3
        assert all(type(v) is int for v in edit)
        row, field, oven = edit
        assert 0 <= row < 40 and field in (0, 1) and oven in (0, 1)
        assert current[row] != (field, oven)
        current[row] = (field, oven)
        access(current)
        if day == 37:
            assert initial[row] == (1, 1)
            assert current[row] == ((0, 1) if seed <= 20 else (1, 0))
        else:
            assert current == initial


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    maps = [check(seed) for seed in range(1, 25)]
    assert len(set(maps[:16])) == 16
    for field_seed in range(17, 21):
        _, field_edits = make(field_seed)
        _, oven_edits = make(field_seed + 4)
        assert field_edits[49] == oven_edits[49]
    print("Passed all 24 seeds, 16 distinct maps and 4 matched triples.")
