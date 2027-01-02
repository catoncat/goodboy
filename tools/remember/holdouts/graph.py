"""A sealed graph-stream task with independent observation and transition models."""
from functools import lru_cache
from itertools import combinations
from random import Random


def make():
    note = (
        "Four outposts 0..3 surround a hub 4. A report 0..3 brings up the "
        "undirected link from that outpost to the next one clockwise, wrapping "
        "at four. Reports 4..7 bring up the corresponding link to the hub. "
        "Duplicate reports leave the link active. Report 8 clears all links. "
        "After every report, including repeats, add one point per unordered "
        "pair of stations that remains connected after losing any one active "
        "link. Disconnected pairs never score. The hand-written baseline "
        "stores an eight-bit link mask, the current protected-pair count and "
        "a running u32 score. On a new link it propagates spoke reachability "
        "both ways around the rim using three four-bit steps per direction. "
        "A complete rim is handled separately. Work is constant per report, "
        "with no propagation for repeats or after all ten pairs are safe."
    )

    # Mathematical definition: intersect the connected-pair sets for all
    # single-link failures, including the no-failure case for an empty graph.
    endpoints = ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4), (1, 4), (2, 4), (3, 4))

    @lru_cache(maxsize=256)
    def protected(active):
        keep = set(combinations(range(5), 2))
        for lost in (None, *active):
            reach = [{i} for i in range(5)]
            for edge in active:
                if edge != lost:
                    x, y = endpoints[edge]
                    reach[x].add(y)
                    reach[y].add(x)
            for middle in range(5):
                for group in reach:
                    if middle in group:
                        group.update(reach[middle])
            keep = {(x, y) for x, y in keep if y in reach[x]}
        return len(keep)

    def query(word):
        active = set()
        score = 0
        for report in word:
            if report == 8:
                active.clear()
            else:
                active.add(report)
                score += protected(frozenset(active))
        return score

    # Independent certificate: choose the side of a cut without the hub.
    # A cut crossed by fewer than two live links rules out all its pairs.
    cuts = []
    for side in range(1, 16):
        clockwise = (side >> 1) | ((side & 1) << 3)
        edges = (side ^ clockwise) | (side << 4)
        separated = 0
        for index, (x, y) in enumerate(combinations(range(5), 2)):
            if ((side >> x) ^ (side >> y)) & 1:
                separated |= 1 << index
        cuts.append((edges, separated))

    def step(state, symbol):
        updated = 0 if symbol == 8 else state | (1 << symbol)
        possible = 1023
        for edges, separated in cuts:
            if (edges & updated).bit_count() < 2:
                possible &= ~separated
        return updated, possible.bit_count()

    def sample(seed, n, mode):
        rng = Random(seed)
        if n < 0 or mode not in (0, 1, 2):
            raise ValueError((n, mode))
        if mode == 0:
            return [rng.randrange(9) for _ in range(n)]
        if mode == 1:
            # Short regional commissioning tests with repeated telemetry.
            reports = []
            while len(reports) < n:
                first = rng.randrange(4)
                local = (first, first + 4, 4 + (first + 1) % 4)
                reports.extend(rng.choices(local, k=rng.randint(4, 12)))
                reports.append(8)
            return reports[:n]
        # Longer deployments start with an inspection of the outer ring.
        reports = []
        while len(reports) < n:
            reports.extend(rng.sample(range(4), 4))
            reports.extend(rng.choices(range(8), k=rng.randint(43, 139)))
            reports.append(8)
        return reports[:n]

    return 9, query, 0, step, _BASELINE, sample, note


_BASELINE = """fn clockwise(bits: u32) -> u32 {
    return ((bits << 1u) & 15u) | (bits >> 3u);
}

fn counter(bits: u32) -> u32 {
    return (bits >> 1u) | ((bits & 1u) << 3u);
}

fn safe(links: u32) -> u32 {
    let rim = links & 15u;
    let spokes = links >> 4u;
    if rim == 15u {
        if (spokes & (spokes - 1u)) != 0u { return 10u; }
        return 6u;
    }
    if (spokes & (spokes - 1u)) == 0u { return 0u; }
    // The broken rim consists of paths. Find every vertex strictly
    // reached from a spoke in each direction, through active rim edges.
    var left = clockwise(spokes & rim);
    var right = counter(spokes) & rim;
    each i in 2u {
        left = left | clockwise(left & rim);
        right = right | (counter(right) & rim);
    }
    // All cycles contain the hub. Each protected outpost lies on a
    // path between two distinct spokes, possibly as an endpoint.
    let members = (left & right) | ((left | right) & spokes);
    let halves = members - ((members >> 1u) & 5u);
    let count = (halves & 3u) + (halves >> 2u);
    return (count * (count + 1u)) >> 1u;
}

fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        var links = 0u;
        var current = 0u;
        var score = 0u;
        each i in len(line) {
            let report = line[i] - 48u;
            if report == 8u {
                links = 0u;
                current = 0u;
            } else if current != 10u {
                let updated = links | (1u << report);
                if updated != links {
                    links = updated;
                    current = safe(links);
                }
            }
            score = score + current;
        }
        print(show(score));
    }
}
"""
