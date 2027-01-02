"""Oracle for fold registration. The planner never supplies oracle values."""
from functools import lru_cache
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
NAMES = "fold-west fold-east tuck-west tuck-east spin turn locator lamp radiograph rebind".split()
NO = 99


def starts(w, stock):
    # Two addresses per lane, with even numbers facing out.
    if stock == "both":
        return frozenset(range(2*w))
    if stock == "ends":
        return frozenset((0, 2*w-2))
    if stock == "stripe":
        return frozenset(2*i + i%2 for i in range(w))
    if stock == "front":
        return frozenset(range(0, 2*w, 2))
    raise ValueError(stock)


@lru_cache(None)
def machine(w, a):
    # Simulate ALL marks at once by stacking lanes of colored cards.
    # The index on a card remembers its address before the operation.
    lanes = [[(2*i, 0), (2*i+1, 1)] for i in range(w)]
    duration = 1
    replies = [None] * (2*w)
    if a < 4:
        if w < 3 or (a >= 2 and w == 3):
            return None
        if a in (0, 2):
            lanes.reverse()
        span = w//2 if a < 2 else 1
        lifted = lanes[-span:]
        del lanes[-span:]
        for j, layer in enumerate(lifted):
            lanes[-1-j].extend((tag, 1-face) for tag, face in layer)
        if a in (0, 2):
            lanes.reverse()
    elif a == 9:
        if w != 2:
            return None
        duration = 6
        lanes = [[(tag, 0) for tag in range(4)], []]
    else:
        if a == 6:
            replies = ["west" if tag//2 < w//2 else "east" for tag in range(2*w)]
        if a in (7, 8):
            replies = ["front", "back"] * w
        if a == 8:
            if w > 4:
                return None
            duration = 3
            replies = [name + "-" + str(i//2) for i, name in enumerate(replies)]
        if a in (4, 7):
            lanes.reverse()
        if a in (5, 7):
            lanes = [[(tag, 1-face) for tag, face in lane] for lane in lanes]
    targets = {tag: 2*j+face for j, lane in enumerate(lanes) for tag, face in lane}
    return len(lanes), duration, replies, targets


@lru_cache(None)
def branches(w, marks, a):
    _, _, replies, targets = machine(w, a)
    groups = {}
    for tag in marks:
        groups.setdefault(replies[tag], set()).add(targets[tag])
    return {key: frozenset(group) for key, group in groups.items()}


@lru_cache(None)
def best(w, marks, left, omit):
    if w == 2 and marks == {0}:
        return 0, None
    answer = NO, None
    for a in range(len(NAMES)):
        if a == omit:
            continue
        move = machine(w, a)
        if not move or move[1] > left:
            continue
        width, elapsed = move[:2]
        worst = max((reply is not None) + best(width, group, left-elapsed, omit)[0]
                    for reply, group in branches(w, marks, a).items())
        if worst < answer[0]:
            answer = worst, a
            if worst == 0:
                break
    return answer


def oracle(width, stock, deadline, omit=None):
    active = starts(width, stock)
    value = best(width, active, deadline, omit)[0]
    if value == NO:
        return value, (), {}
    traces, queries = [], {}
    for mark in sorted(active):
        w, marks, left = width, active, deadline
        lines, answers = [], []
        while True:
            _, a = best(w, marks, left, omit)
            if a is None:
                if w != 2 or mark != 0 or left < 0:
                    raise AssertionError("oracle stopped early")
                break
            next_w, elapsed, replies, targets = machine(w, a)
            reply = replies[mark]
            lines.append(("ask " if reply is not None else "do ") + NAMES[a])
            if reply is not None:
                queries[tuple(answers)] = tuple(lines)
                answers.append(reply)
            marks = branches(w, marks, a)[reply]
            w, left, mark = next_w, left-elapsed, targets[mark]
        traces.append((tuple(answers), tuple(lines + ["done"])))
    if max(len(answers) for answers, _ in traces) != value:
        raise AssertionError("oracle value disagrees with world replay")
    return value, tuple(traces), queries


def wire(lines):
    return "".join(x + "\n" for x in lines).encode("ascii")


def expect(cmd, answers, lines, code):
    proc = run(cmd, input=wire(answers), capture_output=True, timeout=25)
    if (proc.returncode, proc.stdout) != (code, wire(lines)):
        raise AssertionError((cmd[1:], answers, code, proc.returncode, lines,
                              proc.stdout[:1200], proc.stderr[:600]))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: judge.py TOOL MEMORY   (use - for plain controller)")
    tool, memory = sys.argv[1:]
    flags = [] if memory == "-" else ["--memory", memory]
    sizes = {NO: 0, 0: 0, 1: 0, 2: 0}
    worlds = invalid = deletions = 0
    with TemporaryDirectory(prefix="gb-fold-") as tmp:
        binary = str(Path(tmp) / "controller")
        run([tool, "controller", *flags, binary, str(HERE / "model.boy")], check=True)
        for row in (HERE / "cases.tsv").read_text().splitlines():
            args = row.split("\t")
            cmd = [binary, *args]
            task = int(args[0]), args[1], int(args[2])
            value, traces, queries = oracle(*task)
            sizes[value] = sizes.get(value, 0) + 1
            if value == NO:
                expect(cmd, (), (), 3)
            else:
                for answers, lines in traces:
                    expect(cmd, answers, lines, 0)
                    worlds += 1
                for prefix, lines in queries.items():
                    for suffix in ((), ("bad-reading",)):
                        expect(cmd, prefix + suffix, lines, 2)
                        invalid += 1
            # Independent checks of removable actions, without a learned card.
            if task in ((7, "stripe", 4), (9, "ends", 3)):
                if oracle(*task, omit=8)[:2] != (value, traces):
                    raise AssertionError("removing radiograph changed the answer")
                new_value, new_traces, _ = oracle(*task, omit=0)
                expected_change = 1 if task[1] == "stripe" else 0
                if new_value != value + expected_change or new_traces == traces:
                    raise AssertionError("wrong value or tie after removing fold-west")
                deletions += 2
            best.cache_clear()
            branches.cache_clear()
    print(f"PASS {sum(sizes.values())} inputs, {worlds} world traces, {sizes[NO]} refusals, "
          f"{invalid} bad/absent replies, {deletions} oracle deletion checks")
    print("worst observations", {k: sizes[k] for k in sorted(sizes) if k != NO})


if __name__ == "__main__":
    main()
