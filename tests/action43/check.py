"""Independent finite-horizon test, with no state merging or value iteration.

The extra Python interpreter is for the test only. Build the Goodboy solver
once for many inputs. Recompile the actual emitted functions in small groups
and execute all initial worlds. Use the shell suite for public CLI coverage.
"""
from pathlib import Path
import collections, random, subprocess, tempfile

ROOT = Path(__file__).resolve().parents[2]
GB = ROOT/'build/goodboy'
TABLE = Path(__file__).with_name('table.boy')
LIB = GB.with_name('action.boy')


def run(*args, stdin='', statuses=(0,)):
    p = subprocess.run(args, input=stdin, text=True, capture_output=True, timeout=15)
    if p.returncode not in statuses:
        raise RuntimeError(f'{args}: {p.returncode} {p.stderr}')
    return p


def cases():
    # Four hidden destinations require two observations. The first signal
    # only reveals the parity; the second only the high bit.
    reveal = [[(s, 1, 1+s%2), (s, 1, 1+s//2)] +
              [(5, int(a == s), 0) for a in range(4)] for s in range(6)]
    for latency in [2, 3, 4]:
        yield 4, latency, reveal
    r = random.Random(44171)
    for k in range(253):
        n, limit = r.randrange(2, 5), r.randrange(2, 6)
        table = []
        for s in range(6):
            row = []
            for a in range(6):
                dest, cost, reply = r.randrange(6), r.choice([0, 1, 1, 1, 2]), 0
                if a < 2:
                    reply = r.choice([1, 2, 3])
                    if k % 3:
                        dest, cost = s, 1
                if a >= 2 and k % 4 == 1 and a == s+2:
                    dest, cost = 5, 1
                if s == 5 and k % 5 != 0:
                    dest = 5
                row.append((dest, cost, reply))
            table.append(row)
        yield n, limit, table


def reference(table, worlds, allowance):
    """Expand raw histories under a hard question allowance, no memoization."""
    if all(s == 5 for s, _ in worlds):
        return True
    if any(time == 0 for _, time in worlds):
        return False
    for a in range(6):
        parts = collections.defaultdict(list)
        for s, time in worlds:
            t, dt, reply = table[s][a]
            if not dt or dt > time:
                break
            parts[reply].append((t, time-dt))
        else:
            if 0 in parts and len(parts) > 1:
                continue
            rest = allowance - int(0 not in parts)
            if rest >= 0 and all(reference(table, branch, rest) for branch in parts.values()):
                return True
    return False


def replay(d, products):
    # Keep the original policy bodies verbatim, only give each main a name.
    program, dispatch, tests = [], [], []
    for k, (idx, body, table, n, limit, best) in enumerate(products):
        program.append(body.replace('fn main()', f'fn case{k}()', 1))
        dispatch.append(f'if which == {k} {{ return case{k}(); }}')
        tests.append((idx, k, table, n, limit, best))
    src = d/'products.boy'
    src.write_text('\n'.join(program+['fn main() -> int { let which=parse(arg(0u));']+dispatch+['return 1; }']))
    run(GB, 'build', d/'apps', src)
    count = 0
    for idx, k, table, n, limit, best in tests:
        raw = ''.join(str(v) for row in table for cell in row for v in cell)
        observed = []
        for start in range(n):
            # The executable gets the case number only, never the true world.
            s, elapsed, transcript, sent = start, 0, [], []
            while True:
                p = run(d/'apps', str(k), stdin=''.join(sent), statuses=(0, 2))
                # With only the same public inputs, a fresh runtime search
                # must produce the same actions at every observed prefix.
                live = run(d/'controller', str(n), str(limit), raw,
                           stdin=''.join(sent), statuses=(0, 2))
                assert (live.returncode, live.stdout) == (p.returncode, p.stdout), (idx, sent)
                lines = p.stdout.splitlines()
                assert lines[:len(transcript)] == transcript
                for line in lines[len(transcript):]:
                    transcript.append(line)
                    if line == 'done':
                        assert p.returncode == 0 and s == 5 and line == lines[-1]
                        break
                    kind, a = line.split()
                    s, dt, reply = table[s][int(a)]
                    elapsed += dt
                    assert dt and elapsed <= limit and kind == ('ask' if reply else 'do'), (idx, start, lines)
                    if reply:
                        assert p.returncode == 2 and lines == transcript
                        sent.append(f'{reply}\n')
                assert len(transcript) == len(lines)
                if p.returncode == 0:
                    assert transcript[-1] == 'done'
                    break
                assert transcript[-1].startswith('ask ') and len(sent) <= limit
            count += 1
            observed.append(len(sent))
        assert max(observed) == best, (idx, best, observed)
    return count


def main():
    with tempfile.TemporaryDirectory(prefix='gb-action-oracle-') as temp:
        d = Path(temp)
        shape = run(GB.with_name('goodboy-cc'), '--action-shape', LIB, TABLE)
        (d/'shape.boy').write_text(shape.stdout)
        run(GB, 'release', d/'synth', LIB, d/'shape.boy', TABLE)
        run(GB, 'controller', d/'controller', TABLE)
        products, stats, executed = [], collections.Counter(), 0
        clairvoyant = masked = 0
        physical_only, needs_information = [], []
        for idx, (n, limit, table) in enumerate(cases()):
            raw = ''.join(str(v) for row in table for cell in row for v in cell)
            histories = [(i, limit) for i in range(n)]
            best = next((k for k in range(limit+1) if reference(table, histories, k)), None)
            # If an implementation cheats by knowing the hidden initial state,
            # it will call some impossible cases successes.
            known = all(reference(table, [h], limit) for h in histories)
            assert best is None or known
            clairvoyant += int(known)
            # Preserve effects, durations, legality and the cost of sensing.
            # Make all nonempty replies identical. An observation can still
            # be useful as a physical move, even if it cannot reveal a bit.
            muted = [[(s, dt, int(bool(reply))) for s, dt, reply in row] for row in table]
            muted_raw = ''.join(str(v) for row in muted for cell in row for v in cell)
            blind = reference(muted, histories, limit)
            trial = run(d/'synth', str(n), str(limit), muted_raw, statuses=(0, 3))
            assert (trial.returncode == 0) == blind
            assert not blind or best is not None
            assert best != 0 or blind
            masked += int(blind)
            if best and blind:
                physical_only.append(idx)
            if best and not blind:
                needs_information.append(idx)
            p = run(d/'synth', str(n), str(limit), raw, statuses=(0, 3))
            assert (p.returncode == 0) == (best is not None), (idx, n, limit, raw, best)
            stats[str(best)] += 1
            if best is None:
                impossible = run(d/'controller', str(n), str(limit), raw, statuses=(3,))
                assert not impossible.stdout, idx
            if best is not None:
                assert f'Worst observations {best},' in p.stdout
                products.append((idx, p.stdout, table, n, limit, best))
                if len(products) == 24:
                    executed += replay(d, products)
                    products = []
        if products:
            executed += replay(d, products)
        print('cases', sum(stats.values()), 'minimum worst observations', dict(sorted(stats.items())))
        print('feasible with no questions / normal / leaked initial world', stats['0'], sum(stats.values())-stats['None'], clairvoyant)
        print('one shared answer while preserving effects and time', masked)
        print('sensing action needed but a fixed answer suffices', physical_only)
        print('ability to distinguish replies required', needs_information)
        print('all initial states of feasible cases replayed by plan and controller', executed)


if __name__ == '__main__':
    main()
