"""All starts of the paired pigment problem, in two syntactic encodings."""
from collections import Counter
from itertools import combinations, combinations_with_replacement
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def search(k, start, opened):
    # The independent state consists of an unordered pair, not per-field counts.
    seen = {start}
    work = [start]
    while work:
        a, b = work.pop()
        if (a, b) == (0, 1):
            return True
        if a == b:
            targets = [((a + 1) % k,) * 2]
        else:
            targets = [(0, 1)]
        if opened and a == 0:
            targets.append(tuple(sorted((1, b))))
        for nxt in targets:
            if nxt not in seen:
                seen.add(nxt)
                work.append(nxt)
    return False


def program(k, opened, reverse):
    colors = [f'ink{j}' if not reverse else f'bin{k-j}' for j in range(k)]
    names = colors + ['stamp']
    steps = [f'2u {x} -> 2u {colors[(i+1)%k]}' for i, x in enumerate(colors)]
    pair = f'{colors[0]} + {colors[1]}'
    for i, j in combinations(range(k), 2):
        if (i, j) != (0, 1):
            steps.append(f'{colors[i]} + {colors[j]} -> {pair}')
    if opened:
        steps.append(f'{colors[0]} -> {colors[1]}')
    steps.append(f'{pair} -> stamp worth 8u')
    if reverse:
        names.reverse()
        steps.reverse()
    declarations = '\n'.join(f'    private {name};' for name in names)
    moves = '\n'.join(f'        Act{j}: {s};' for j, s in enumerate(steps))
    fields = '\n'.join(f'        turn_write(t, {c}(0u), s[{j}u] - 48u);'
                       for j, c in enumerate(colors))
    return f"""world Dye(1u) {{
{declarations}
}}
intent Print for each priority 1u {{
    seek 7u limit 8192u {{
{moves}
    }}
}}
fn main() {{
    each j in argc() {{
        let s = arg(j);
        let a = Dye(16u, 128u, 0u);
        let w = a.world;
        let t = turn_begin(turn_new(w, 12u), 0u, 0u);
{fields}
        if turn_commit(t,0u) != 0u {{ panic("setup"); }}
        let b = barriers(a);
        let claim = stays_zero(b, stamp(0u));
        let mask = partition(b, stamp(0u));
        let lens = refine_zero(b,stamp(0u),4096u);
        write(show(u32(lens.proved)) + " " + lens.reason + " " + show(lens.groups) + " " + show(lens.trials) + " " + show(lens.states) + " ");
        each d in 7u {{
            let commits = advance(a,d+1u);
            let stats = agenda_stats(a);
            if stats.error + stats.full + stats.clipped != 0u {{ panic("incomplete"); }}
        }}
        print(s + " " + show(u32(claim)) + " " + show(mask) + " " + show(world_now(w,stamp(0u))));
    }}
}}
"""


def test(tmp, compiler):
    probe = HERE.parent / 'transfer' / 'project.boy'
    src, exe = tmp / 'dye.boy', tmp / 'dye'
    answers = {}
    for reverse in (False, True):
        totals = Counter()
        for k in (3, 4, 5, 6):
            starts = list(combinations_with_replacement(range(k), 2))
            tags = [''.join(str(pair.count(i)) for i in range(k)) for pair in starts]
            for opened in (False, True):
                expected = [search(k, pair, opened) for pair in starts]
                assert expected == [opened or a != b for a, b in starts]
                src.write_text(program(k, opened, reverse))
                subprocess.run([compiler, 'build', exe, src, probe], check=True)
                rows = subprocess.check_output([exe, *tags], text=True).splitlines()
                assert len(rows) == len(starts)
                summary = []
                for pair, tag, possible, row in zip(starts, tags, expected, rows):
                    proof, reason, groups, trials, states, echo, standard, mask, native = row.split()
                    assert echo == tag and standard in ('0', '1') and proof in ('0', '1')
                    assert 0 <= int(trials) <= 4096
                    claims = (int(standard), int(mask) != 0, int(proof))
                    assert int(native) == int(possible), (k, pair, row)
                    assert not (possible and any(claims)), ('false proof', k, pair, row)
                    totals['possible'] += possible
                    totals['zeros'] += not possible
                    for name, value in zip(('prior', 'two-pile', 'refined'), claims):
                        totals[name] += value
                    key = (k, opened, pair)
                    if reverse and answers[key] != claims:
                        totals['order differences'] += 1
                    answers[key] = claims
                    if not possible:
                        summary.append((reason, int(groups), int(trials), int(states)))
                if not opened:
                    print('reversed' if reverse else 'original', k, summary)
        assert totals['possible'] == 86 and totals['zeros'] == 18
        assert totals['refined'] == 18 and not totals['order differences'], totals
        print(dict(totals), 'no false proof', flush=True)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    cc = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
    with tempfile.TemporaryDirectory() as directory:
        test(Path(directory), cc)
