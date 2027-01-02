"""Exhaust small keep-mask x deadline grids without changing any action rules.

For each loose endpoint compare the result of a fresh exact search at every
tighter point to the single certificate obtained by replaying the loose policy
on all initial worlds. The bound concerns visible plans, not emitted comments.
"""
from collections import Counter
from itertools import product
import json

from judge import BLOCKED, NEVER, cases, oracle


def boards():
    # 8**4 tables. Two initial non-goal states and two actions each, with a
    # fixed idle goal. A transition may change state while giving a reply.
    def choices(s):
        return (BLOCKED, (s, 1, 0), (1-s, 1, 0), (2, 1, 0), (2, 2, 0),
                (s, 1, 1), (s, 1, 2), (2, 1, s+1))
    for cells in product(choices(0), choices(0), choices(1), choices(1)):
        yield "tiny", 2, 4, (cells[:2], cells[2:], ((2, 1, 0), (2, 1, 0)))
    # Include strict interiors in BOTH dimensions, variable hidden times,
    # three to five action IDs, and answer-specific action requirements.
    for _, n, budget, table, _ in cases():
        if 3 <= len(table[0]) <= 5:
            yield "larger", n, min(7, budget), table


def needs(n, table, policy):
    if policy == NEVER:
        return 0, 0
    support = worst = 0
    for state in range(n):
        tree, spent = policy[1], 0
        while tree:
            action, answers = tree
            support |= 1 << action
            state, cost, reply = table[state][action]
            assert cost > 0
            spent += cost
            tree = dict(answers)[reply]
        assert state == len(table) - 1
        worst = max(worst, spent)
    return support, worst


def check(n, limit, table, stats):
    width = len(table[0])
    answers = {}
    for keep in range(1, 1 << width):
        mask = format(keep, f"0{width}b")[::-1]
        for t in range(limit + 1):
            answers[keep, t] = oracle(n, t, table, mask)
    stats["solves"] += len(answers)
    for (upper, time), expected in answers.items():
        ids, minimum_time = needs(n, table, expected)
        lower = upper
        while lower:
            removed = upper ^ lower
            for t in range(time + 1):
                same = answers[lower, t] == expected
                predicted = not (ids & removed) and minimum_time <= t
                assert same == predicted, (table, upper, time, lower, t, expected, ids, minimum_time)
                stats["comparisons"] += 1
                if same and expected != NEVER and time - t >= 2 and removed & (removed-1):
                    stats["feasible_rectangles_with_interior"] += 1
                    # Require a strict interior point on both axes.
                    sub = (removed - 1) & removed
                    while sub:
                        for middle_t in range(t + 1, time):
                            assert answers[lower | sub, middle_t] == expected
                            stats["interior_checks"] += 1
                        sub = (sub - 1) & removed
            lower = (lower - 1) & upper


if __name__ == "__main__":
    stats = Counter()
    for group, n, deadline, table in boards():
        stats[group] += 1
        check(n, deadline, table, stats)
    assert stats["tiny"] == 4096 and stats["interior_checks"]
    print(json.dumps(stats, sort_keys=True))
