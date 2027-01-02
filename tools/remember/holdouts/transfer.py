"""Private evaluation task. Load after freezing the method under test."""
from functools import lru_cache
from random import Random


def make():
    # An inspection robot starts at viewpoint 0. Each inspection can be
    # performed at either of the named viewpoints. Moving in opposite
    # directions around the four-stop circuit has different prices.
    sites = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
    distance = ((0, 2, 5, 2), (1, 0, 3, 3), (4, 3, 0, 1), (4, 6, 5, 0))

    def query(word):
        # Direct minimization over both possible first service locations.
        # tail[v] prices the remaining suffix from a robot standing at v.
        tail = (0, 0, 0, 0)
        for symbol in reversed(word):
            a, b = sites[symbol]
            x, y = tail[a], tail[b]
            tail = tuple(min(row[a] + x, row[b] + y) for row in distance)
        return tail[0]

    # Separate forward shortest-path certificate. Entries are the relative
    # costs of finishing the prefix and being ready at each viewpoint.
    # Start from the actual track edges, including in the initial closure.
    clockwise = (2, 3, 1, 4)
    counter = (2, 1, 3, 5)

    def spread(cost):
        # Positive edges make every shortest path simple, at most three hops.
        for _ in range(3):
            for u in range(4):
                right, left = (u + 1) % 4, (u - 1) % 4
                cost[right] = min(cost[right], cost[u] + clockwise[u])
                cost[left] = min(cost[left], cost[u] + counter[u])
        return tuple(cost)

    start = spread([0, 100, 100, 100])

    @lru_cache(maxsize=None)
    def step(state, symbol):
        # After servicing, both surviving endpoints retain their old costs.
        # Closure restores all possible ready positions. The maximum shortest
        # distance is six. Each symbol plus the signed gap between its two
        # surviving costs determines the next vector, at most 6*13+1 states.
        valid = sites[symbol]
        delta = min(state[i] for i in valid)
        costs = [state[i] - delta if i in valid else 100 for i in range(4)]
        return spread(costs), delta

    goodboy = """fn main() {
    let first = "000112";
    let second = "123233";
    let travel = "0252103343014650";
    while true {
        let inspection = read_line();
        if eof() { break; }
        var rowA = 0u;
        var rowB = 0u;
        var costA = 0u;
        var costB = 0u;
        each i in len(inspection) {
            let task = inspection[i] - 48u;
            let a = first[task] - 48u;
            let b = second[task] - 48u;
            var nextA = costA + (travel[rowA + a] - 48u);
            var nextB = costA + (travel[rowA + b] - 48u);
            let viaA = costB + (travel[rowB + a] - 48u);
            let viaB = costB + (travel[rowB + b] - 48u);
            if viaA < nextA { nextA = viaA; }
            if viaB < nextB { nextB = viaB; }
            rowA = a * 4u;
            rowB = b * 4u;
            costA = nextA;
            costB = nextB;
        }
        if costB < costA { costA = costB; }
        print(show(costA));
    }
}
"""

    def sample(seed, n, mode):
        r = Random(seed)
        if mode == 0:
            return [r.randrange(6) for _ in range(n)]
        if mode == 1:
            # The active zone drifts, making one location useful for a while.
            common = ((0, 1, 2), (0, 3, 4), (1, 3, 5), (2, 4, 5))
            site = r.randrange(4)
            out = []
            for _ in range(n):
                if r.randrange(13) == 0:
                    site = (site + r.choice((1, 2, 3))) % 4
                out.append(r.choice(common[site]))
            return out
        if mode == 2:
            # Alternating disjoint viewing pairs with occasional new orders.
            a = r.randrange(6)
            out = []
            for _ in range(n):
                a = r.randrange(6) if r.randrange(7) == 0 else 5 - a
                out.append(a)
            return out
        raise ValueError('unknown distribution')

    note = (
        '环轨巡检。机器人从 0 号站出发，按给定顺序完成每次巡检。任务 0 至 5 '
        '可选的观测站分别为 01、02、03、12、13、23，每次必须到其中一个站。'
        '从 0、1、2、3 号站顺时针前进一站分别耗能 2、3、1、4，逆时针分别为 '
        '2、1、3、5。原地观测免费，末尾无需返航。求最小总能耗，空串为零。'
        '常规基线预存 16 个站间距离和 12 个端点，每步只保留两个站的行偏移与'
        '两个累计费用，读取四个距离，做四次加法和两次取小。'
    )
    return len(sites), query, start, step, goodboy, sample, note
