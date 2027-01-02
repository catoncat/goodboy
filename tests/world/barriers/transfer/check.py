"""Exhaust legal state graphs independently and ask the native analyzer."""
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
COMPILER = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
SOLO = 'RiseSolo: lift -> deck;\n        LowerSolo: deck -> lift;'


def exhaust(start, changes):
    """Every step spends and produces disjoint goods, with no guards."""
    seen, todo = {start}, [start]
    while todo:
        cur = todo.pop()
        for delta in changes:
            assert len(delta) == len(cur)
            nxt = tuple(x + dx for x, dx in zip(cur, delta))
            if min(nxt) >= 0 and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def programs():
    # One coordinate per input field, then one for the result.
    workshop = [(s, p, b) for s, p, b in product(range(9), repeat=3)
                if 3 * s + p + 2 * b <= 8]
    yield ('workshop', 'Workshop', ['sheet', 'piece', 'buckle', 'kit'],
           workshop, [(-1, 3, 0, 0), (1, -3, 0, 0), (0, -2, 1, 0),
                      (0, 2, -1, 0), (-1, 0, -1, 1)],
           lambda s, p, b: 3 * s + p + 2 * b >= 5)
    theater = [x for x in product(range(4), repeat=4) if sum(x) in (2, 3)]
    changes = [(-1, 1, 0, 0, 0), (1, -1, 0, 0, 0),
               (0, -2, 2, 0, 0), (0, 2, -2, 0, 0),
               (0, 0, -1, 1, 0), (0, 0, 1, -1, 0), (-1, 0, 0, -1, 1)]
    fields = ['wings', 'lift', 'deck', 'front', 'picture']
    yield ('theater', 'Theater', fields, theater, changes,
           lambda w, l, d, f: w + l + d + f == 3 or w + l == 1)
    yield ('solo', 'Theater', fields, [x for x in theater if sum(x) == 2],
           changes + [(0, -1, 1, 0, 0), (0, 1, -1, 0, 0)], lambda *x: True)

    # Coordinates here are raw, rinsed, clean, packed and done. Source order differs.
    batches = [x for x in product(range(4), repeat=4) if sum(x) == 3]
    yield ('batches', 'Batches', ['raw', 'rinsed', 'clean', 'packed', 'done'],
           batches, [(-1, 1, 0, 0, 0), (1, -1, 0, 0, 0),
                     (0, -3, 3, 0, 0), (0, 2, -2, 0, 0),
                     (0, 0, -1, 1, 0), (0, 0, 1, -1, 0), (-1, 0, 0, -2, 1)],
           lambda r, s, c, p: c + p == 2)


def probe(name, world, fields):
    template = (HERE / (world.lower() + '.boy')).read_text()
    if name == 'solo':
        assert template.count('// SOLO') == 1
        template = template.replace('// SOLO', SOLO)
    writes = '\n'.join(f'    turn_write(t, {key}(0u), s[{i}u] - 48u);'
                       for i, key in enumerate(fields[:-1]))
    reads = '\n'.join(f'        write(" " + show(world_now(w, {key}(0u))));'
                      for key in fields)
    return template + f"""
fn run(s: str) {{
    let a = {world}(32u, 128u, 0u);
    let w = a.world;
    let t = turn_begin(turn_new(w, 8u), 0u, 0u);
{writes}
    if turn_commit(t, 0u) != 0u {{ panic("setup"); }}
    let b = barriers(a);
    let result = {fields[-1]}(0u);
    write(s + " " + show(u32(stays_zero(b, result))) + " " + show(partition(b, result)));
    let lens = refine_zero(b,result,4096u);
    write(" " + show(u32(lens.proved)) + " " + show(lens.count) + " " + show(lens.trials) + " ");
    if lens.reason != "closed" {{ write("-"); }}
    else {{ each i in len(lens.group) {{ write(show(lens.group[i])); }} }}
    each d in 5u {{
        let n = advance(a, d + 1u);
        let stats = agenda_stats(a);
        if stats.clipped + stats.error + stats.full != 0u {{ panic("incomplete search"); }}
{reads}
    }}
    print("");
}}
fn main() {{
    each k in argc() {{ run(arg(k)); }}
}}
"""


def run(folder, name, world, fields, inputs, changes, predicted):
    src = folder / (name + '.boy')
    exe = folder / name
    graphs = []
    for opening in inputs:
        seen = exhaust((*opening, 0), changes)
        assert predicted(*opening) == any(state[-1] for state in seen), opening
        graphs.append(seen)
    src.write_text(probe(name, world, fields))
    subprocess.run([COMPILER, 'build', exe, src, HERE / 'project.boy'], check=True)
    args = [''.join(map(str, x)) for x in inputs]
    rows = subprocess.check_output([exe, *args], text=True).splitlines()
    assert len(rows) == len(inputs)
    proved, projected, reached, masks = 0, 0, 0, set()
    learned, questions, trials = set(), [], []
    for opening, tag, seen, row in zip(inputs, args, graphs, rows):
        echo, claim, mask, refined, splits, cost, groups, *trace = row.split()
        assert echo == tag and claim in ('0', '1') and len(trace) == 5 * len(fields)
        prior = (*opening, 0)
        for k in range(0, len(trace), len(fields)):
            state = tuple(map(int, trace[k:k + len(fields)]))
            assert state in seen
            delta = tuple(y - x for x, y in zip(prior, state))
            assert state == prior or delta in changes, (name, opening, delta)
            prior = state
        possible = predicted(*opening)
        assert bool(prior[-1]) == possible, (name, opening, prior)
        assert not (possible and claim == '1'), ('unsound', name, opening)
        assert int(refined) == int(not possible), (name, tag, refined, groups)
        if groups != "-":
            assert claim == "0" and len(groups) == len(fields)
            learned.add(groups)
            questions.append(int(splits))
            trials.append(int(cost))
        if int(mask) > 0:
            assert not possible, ('false projection', name, opening, mask)
            projected += 1
            masks.add(int(mask))
        if possible:
            reached += 1
        elif claim == '1':
            proved += 1
    zeros = len(inputs) - reached
    if name == 'workshop':
        assert projected == 0
    else:
        assert projected == zeros, (name, projected, zeros)
        assert all(mask.bit_count() == 2 for mask in masks), (name, masks)
    if learned:
        print(f'{name} refinement: {len(trials)} exclusions, {sum(trials)} trials, '
              f'{min(questions)}..{max(questions)} splits, groups {sorted(learned)}')
    print(f'{name}: {len(inputs)} starts, {zeros} impossible, {proved} standard proofs, '
          f'{projected} projected proofs, {reached} reached, masks={sorted(masks)}')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        for case in programs():
            run(Path(tmp), *case)
