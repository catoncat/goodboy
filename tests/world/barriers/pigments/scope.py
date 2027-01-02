"""Theater size, a dormant third-day dependency, and two Delta opening queries."""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[3] / 'examples'
PLAY = (HERE.parent / 'transfer' / 'theater.boy').read_text()
BUDGET = 4096


def change(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


def theater(rows, variant):
    src = change(PLAY, 'Theater(1u)', f'Theater({rows}u)')
    extra = ''
    setup = ''
    if variant != 'plain':
        extra = '\n    edge unused;'
    if variant in ('locked', 'invited'):
        extra += '\n    shared permit;'
        src = change(src, 'for each priority', 'for each near 1u priority')
        src = change(src, '// SOLO',
                     'Invite when tick > 2u && permit[target] > 0u: wings -> front;')
        setup = f'turn_write(t,permit(1u),{int(variant == "invited")}u);'
    src = change(src, 'private picture;', 'private picture;' + extra)
    return src + f"""
fn main() {{
    let a = Theater(96u, 180u, 0u);
    let w = a.world;
    let t = turn_begin(turn_new(w, 2u), 0u, 0u);
    turn_write(t,wings(0u),2u);
    {setup}
    if turn_commit(t,0u) != 0u {{ panic("setup"); }}
    let b = barriers(a);
    let r = refine_zero(b,picture(0u),{BUDGET}u);
    print(show(b.map.cells) + " " + show(u32(r.proved)) + " " + r.reason + " " + show(r.trials) + " scans " + show(r.scanned));
    each i in 5u {{
        let n = advance(a,i+1u);
        let stats = agenda_stats(a);
        if stats.error + stats.full + stats.clipped != 0u {{ panic("incomplete"); }}
        print(show(n) + " " + show(world_now(w,wings(0u))) + " " +
              show(world_now(w,front(0u))) + " " + show(world_now(w,picture(0u))));
    }}
}}
"""


def delta():
    host = (EXAMPLES / 'delta_run.boy').read_text()
    return change(host, '    each d in 96u {', f"""
    let b = barriers(a);
    print("cells " + show(b.map.cells));
    each i in 2u {{
        let r = refine_zero(b,skill(i),{BUDGET}u);
        print("actor " + show(i) + " " + r.reason + " " + show(r.trials) + " scans " + show(r.scanned));
    }}
    each d in 96u {{
""")


def test(tmp, driver):
    def run(text, *sources):
        src, exe = tmp / 'probe.boy', tmp / 'probe'
        src.write_text(text)
        subprocess.run([driver, 'build', exe, *sources, src], check=True)
        return subprocess.check_output([exe], text=True).splitlines()

    idle = '0 2 0 0'
    for n, variant in [(1, 'plain'), (6, 'plain'), (6, 'padded'), (12, 'plain'),
                       (13, 'plain'), (40, 'plain'), (6, 'locked'), (6, 'invited')]:
        result, *ticks = run(theater(n, variant))
        cells, proof, reason, trials, _, scans = result.split()
        assert proof in ('0', '1') and 0 <= int(trials) <= BUDGET
        invited = variant == 'invited'
        assert int(proof) == int(not invited), (n, variant, result)
        assert (int(scans) > 0) == (int(cells) > 64)
        expected = [idle] * 2 + ['1 1 1 0', '1 0 0 1', '0 0 0 1'] if invited else [idle] * 5
        assert ticks == expected, (n, variant, ticks)
        print(n, variant, cells, proof, reason, trials, 'scans', scans, 'picture', ticks[-1].split()[-1])
    summary = run(delta(), EXAMPLES / 'delta.boy')
    assert summary[0].startswith('cells ') and summary[3].startswith('T 1 ')
    for i in range(2):
        assert summary[1+i].startswith(f'actor {i} ')
    print('Delta opening')
    print(*summary[:3], sep='\n')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    cc = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
    with tempfile.TemporaryDirectory() as folder:
        test(Path(folder), cc)
