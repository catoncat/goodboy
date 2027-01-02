"""Mark every vacant plot used in any minimum-walk two-well plan.
Each home (1) visits one well. Each well serves exactly two homes.
"""

from itertools import combinations

seed = "110010000100000"


def respond(bits: str) -> str:
    n = len(bits)
    homes = {i for i, bit in enumerate(bits) if bit == "1"}
    vacant = set(range(n)) - homes

    def walk(site, group):
        return sum(min(abs(site - h), n - abs(site - h)) for h in group)

    costs = {}
    for a, b in combinations(vacant, 2):
        costs[a, b] = min(
            walk(a, pair) + walk(b, homes.difference(pair))
            for pair in combinations(homes, 2)
        )
    best = min(costs.values())
    sites = {i for wells, cost in costs.items() if cost == best for i in wells}
    return "".join("1" if i in sites else "0" for i in range(n))
