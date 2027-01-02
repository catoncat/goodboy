"""Replay every emulsion, response and reachable reader error against a controller and standalone plans."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ORDER = {
    'bench': ('meter strip', 'read notch', 'one brighter', 'one darker',
              'turn holder', 'auto level', 'auto face', 'file proof'),
    'rack': ('one darker', 'turn holder', 'one brighter', 'auto face',
             'auto level', 'read notch', 'meter strip', 'file proof'),
}


def starts(mode, budget):
    radius = 1 if mode == 'strip' else 2
    # Preserve original histories even after two settings coincide.
    return tuple((error, side, budget)
                 for error in range(-radius, radius + 1) for side in (1, -1))


def effect(mode, command, state):
    error, side, left = state
    if side == 0:
        return None
    duration, reply = 1, ''
    if command == 'file proof':
        if side != 1 or error != 0:
            return None
        side = 0
    elif command == 'meter strip':
        reply = f'mark {2 + error * side}'
        duration = 1 if side == 1 else 2
    elif command == 'read notch':
        if abs(error) > {'clear': 2, 'hood': 1, 'strip': 0}[mode]:
            return None
        reply = 'front up' if side == 1 else 'back up'
    elif command == 'one brighter':
        error += 1
    elif command == 'one darker':
        error -= 1
    elif command == 'turn holder':
        side *= -1
    elif command == 'auto level':
        error -= (error > 0) - (error < 0)
        duration = 3
    elif command == 'auto face':
        duration = 2 if side == 1 else 4 + (mode == 'hood')
        side = 1
    else:
        raise ValueError(command)
    if abs(error) > 2 or duration > left:
        return None
    return reply, (error, side, left - duration)


def oracle(mode, budget, layout):
    @lru_cache(None)
    def solve(histories):
        if all(side == 0 for _, side, _ in histories):
            return (0, None, {})
        if any(t <= 0 for _, _, t in histories):
            return None
        best = None
        for command in ORDER[layout]:
            branches = defaultdict(list)
            for state in histories:
                transition = effect(mode, command, state)
                if transition is None:
                    break
                reply, after = transition
                branches[reply].append(after)
            else:
                suffix = {reply: solve(tuple(states)) for reply, states in branches.items()}
                if any(child is None for child in suffix.values()):
                    continue
                cost = int('' not in suffix) + max(child[0] for child in suffix.values())
                # Iterate in equipment priority order. At a tie keep the first.
                if best is None or cost < best[0]:
                    best = (cost, command, suffix)
                    if cost == 0:
                        break
        return best

    result = solve(starts(mode, budget))
    solve.cache_clear()
    return result


def replay(mode, state, tree, probes):
    stdin, stdout = '', ''
    asked = 0
    while tree[1] is not None:
        command = tree[1]
        reply, state = effect(mode, command, state)
        stdout += ('ask ' if reply else 'do ') + command + '\n'
        if reply:
            assert probes.setdefault(stdin, stdout) == stdout
            stdin += reply + '\n'
            asked += 1
        tree = tree[2][reply]
    assert state[1] == 0 and state[2] >= 0
    return stdin, stdout + 'done\n', asked


def expect(cmd, answers, status, expected, timeout=15):
    proc = subprocess.run(cmd, input=answers.encode(), capture_output=True, timeout=timeout)
    if proc.returncode != status or proc.stdout != expected.encode():
        raise AssertionError((cmd[1:], answers, status, expected,
                              proc.returncode, proc.stdout[:500], proc.stderr[-500:]))


def check(tool, memory):
    cases = [line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    limits = {'clear': (5, 6, 8, 11), 'hood': (7, 8, 9, 12), 'strip': (5, 6, 8)}
    assert cases == [[m, str(n), order] for m, times in limits.items()
                     for n in times for order in ORDER]
    counts = Counter()
    runs = errors = differing = 0
    paired = {}
    with tempfile.TemporaryDirectory(prefix='gb-proof-reader-') as temp:
        live = Path(temp)/'controller'
        flags = ['--memory', memory] if memory is not None else []
        subprocess.run([tool, 'controller', *flags, live, HERE/'model.boy'], check=True, timeout=90)
        for row in cases:
            mode, raw, layout = row
            ticks = int(raw)
            plan = oracle(mode, ticks, layout)
            command = [live, *row]
            with tempfile.TemporaryDirectory(dir=temp) as scratch:
                source, product = Path(scratch)/'proof.boy', Path(scratch)/'proof'
                generate = [tool, 'plan', *flags, source, HERE/'model.boy', '--', *row]
                if plan is None:
                    expect(command, '', 3, '')
                    expect(generate, '', 3, '', timeout=90)
                    assert not source.exists() and not source.is_symlink()
                    counts['impossible'] += 1
                    continue
                counts[str(plan[0])] += 1
                expect(generate, '', 0, '', timeout=90)
                header = f'Worst observations {plan[0]}, deadline {ticks}.'
                assert source.is_file() and header in source.read_text().splitlines()[0]
                subprocess.run([tool, 'release', product, source], check=True, timeout=90)
                source.unlink()
                probes = {}
                scripts = [replay(mode, s, plan, probes) for s in starts(mode, ticks)]
                assert max(n for _, _, n in scripts) == plan[0]
                for target in (command, [product]):
                    for answers, expected, _ in scripts:
                        expect(target, answers, 0, expected)
                    for earlier, prompt in probes.items():
                        expect(target, earlier, 2, prompt)
                        expect(target, earlier + 'bad instrument response\n', 2, prompt)
                runs += len(scripts)
                errors += len(probes)
            if layout == 'bench':
                paired[mode, ticks] = plan[0], scripts
            else:
                other, original = paired[mode, ticks]
                assert other == plan[0]
                differing += scripts != original
    assert counts['impossible'] and counts['0'] and counts['1'] and counts['2']
    assert differing and errors and runs
    print('cases', len(cases), 'minimum worst questions', dict(sorted(counts.items())))
    print('layout pairs with changed canonical traces', differing)
    print('controller and standalone plans, each: complete histories', runs,
          'EOF', errors, 'invalid replies', errors, 'refusals', counts['impossible'])
    print('standalone products compiled and run', len(cases) - counts['impossible'],
          'refusals without a source file', counts['impossible'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool', type=Path)
    parser.add_argument('memory', type=Path, nargs='?')
    args = parser.parse_args()
    check(args.tool.resolve(strict=True), args.memory.resolve(strict=True) if args.memory else None)
