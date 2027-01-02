"""Check a night_shift trace on stdin using a hand-scheduled observing log."""

import sys


# Each entry describes one accepted change in EXPECTED. No priority queue,
# expression evaluator or conflict detector is shared with the program.
def observing_log(case, late_forecast):
    blocked = case == 0
    opening = [
        (7, {"cloud9" if case == 1 else "cloud10": 1}),
        (1, {"sample1": 2}),
    ]
    retry = []
    reduction = [(1, {"gain1": 4})]
    if blocked:
        retry.append((2, {"result2": 1}))
    else:
        opening.append((2, {"sample2": 2}))
        reduction.append((2, {"gain2": 1, "result2": 10}))
    opening.extend([
        (3, {"sample3": 1}), (4, {"sample4": 0}),
        (5, {"guide10": 5}), (8, {"forecast8": 10}),
    ])
    retry.append((6, {"guide10": 6}))
    reduction.extend([(3, {"result3": 2}), (4, {"result4": 3})])
    return [
        opening,
        retry,
        reduction,
        [(1, {"gain1": 5, "result1": 50})],
        [(2, {"sample2": 2}), (3, {"sample3": 1}), (4, {"sample4": 2}),
         (8, {"forecast8": late_forecast})],
        [],
        [(2, {"gain2": 1 if blocked else 2, "result2": 13 if blocked else 26}),
         (3, {"result3": 2}), (4, {"gain4": 1, "result4": 15})],
    ]


def goals(case, tick):
    # Each triple gives status, phase and cumulative conflicts for a slot.
    done = (1, 0, 0)
    waiting = (0, 0, 0)
    calibrating = waiting if tick < 3 else done
    expired = waiting if tick == 1 else (3, 0, 0)
    if tick >= 5:
        observations = [(end if tick == 7 else 0, 1, 0) for end in (1, 2, 1)]
    else:
        observations = [(end if tick >= 3 else 0, 1, 0) for end in (1, 2, 2)]
        if case == 0:
            observations[0] = (0 if tick == 1 else 2, 0, 1)
    return [
        (int(tick >= 4), 1, 0), *observations,
        done, (int(tick >= 2), 0, 1), done, done, calibrating, expired,
    ]


FIELDS = ["cloud9", "cloud10", "guide10", "guide11", "forecast8"] + [
    f"{name}{station}" for station in range(1, 5)
    for name in ("sample", "gain", "result")
]


def check(lines):
    stream = iter(enumerate(lines, 1))
    total = 0

    def read(label, length):
        number, line = next(stream, (None, ""))
        words = line.split()
        if len(words) != length + 1 or words[0] != label:
            raise ValueError(f"line {number} expected {label} with {length} integers, got {line!r}")
        return list(map(int, words[1:]))

    def compare(where, actual, expected):
        if actual != expected:
            raise ValueError(f"night {case} {where} expected {expected}, got {actual}")

    def compare_cells(where, values, expected):
        for name, value in zip(FIELDS, values):
            compare(f"{where} {name}", value, expected[name])

    for case in range(3):
        compare("case", read("night", 1), [case])
        ticks = []
        for t in range(1, 8):
            values = read("tick", 3 + len(FIELDS))
            jobs = read("jobs", 30)
            for slot, triple in enumerate(goals(case, t)):
                compare(f"tick {t} job {slot}", tuple(jobs[3*slot:3*slot+3]), triple)
            ticks.append(values)

        # Only the first prediction is specified. Bind the second to one
        # legal code and require consistency in all subsequent snapshots.
        late = ticks[4][3 + FIELDS.index("forecast8")]
        if late not in (10, 11, 12):
            raise ValueError(f"night {case} illegal forecast {late}")
        state = dict.fromkeys(FIELDS, 0)
        history = []
        snapshots = {}
        lessons = 0
        for t, changes in enumerate(observing_log(case, late), 1):
            for actor, delta in changes:
                state.update(delta)
                if any(key.startswith("sample") and value for key, value in delta.items()):
                    lessons += 1
                history.append((t, actor, state.copy()))
            snapshots[t] = state.copy()
            row = ticks[t - 1]
            compare(f"tick {t} time, commits, retained answers",
                    row[:3], [t, len(changes), min(lessons, 3)])
            compare_cells(f"tick {t}", row[3:], state)

        for t in (1, 4):
            row = read("old", 1 + len(FIELDS))
            compare("saved tick", row[0], t)
            compare_cells(f"saved tick {t}", row[1:], snapshots[t])
        for t, actor, expected in reversed(history):
            row = read("commit", 2 + len(FIELDS))
            compare("revision tick and actor", row[:2], [t, actor])
            compare_cells(f"tick {t} after actor {actor}", row[2:], expected)
        total += len(history)

    if next(stream, None) is not None:
        raise ValueError("unexpected data after the last night")
    return total


if __name__ == "__main__":
    try:
        count = check(sys.stdin)
    except ValueError as error:
        sys.exit(f"FAIL {error}")
    print(f"PASS 3 nights, 21 ticks, 210 goal snapshots, {count} commits, 6 historical reads")
