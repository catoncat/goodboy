"""Run a small consent matrix with and without the grant."""
from itertools import product
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("enable assertions")

root = Path.cwd()
source = (root / "tests/world/consent/archive.boy").read_text().split("fn competing")[0]
host = """
fn main() {
    each mask in 4u {
        each edit in 3u {
            each retry in 2u {
                let a = Archive(8u,16u,1u);
                let w = a.world;
                let t = turn_begin(turn_new(w,2u),1u,0u);
                turn_write(t,exportable(1u),mask % 2u);
                turn_write(t,exportable(2u),mask / 2u);
                if turn_commit(t,0u) != 0u { panic("setup"); }
                if edit != 0u && Policy(a,2u,edit - 1u,9u,0u) == 0u { panic("enqueue"); }
                var n = 0u;
                if retry == 1u { n = settle(a,1u); } else { n = advance(a,1u); }
                let s = agenda_stats(a);
                print(show(n) + " " + show(s.conflicts) + " " + show(s.retries) + " " +
                    show(world_now(w,copies(0u))) + " " + show(world_now(w,credit(0u))) + " " +
                    show(world_now(w,credit(1u))) + " " + show(world_now(w,credit(2u))) + " " +
                    show(world_now(w,quota(1u))) + " " + show(world_now(w,quota(2u))) + " " +
                    show(world_now(w,receipts(0u,1u))) + " " + show(world_now(w,receipts(0u,2u))));
            }
        }
    }
}
"""

def expected(mask, edit, retry, consent):
    first = (0, 1, 2, 2)[mask] if consent else 2
    stale = consent and first == 2 and edit != 0
    again = stale and retry == 1
    winner = first
    if stale:
        winner = (2 if edit == 2 else mask % 2) if again else 0
    done, one, two = int(winner != 0), int(winner == 1), int(winner == 2)
    return (done + int(edit != 0), int(stale and not winner), int(again),
            done, 1-done, one, two, 1-one, 1-two, one, two)

cases = list(product(range(4), range(3), range(2)))
with TemporaryDirectory() as work:
    test = Path(work) / "matrix.boy"
    for consent in (True, False):
        want = [expected(*case, consent) for case in cases]
        grant = source[source.index("        grant Copy:"):source.index("        Copy when")]
        test.write_text((source if consent else source.replace(grant, "")) + host)
        lines = check_output([root / "build/goodboy", "run", test], text=True).splitlines()
        assert len(lines) == len(cases)
        for case, row, goal in zip(cases, lines, want):
            got = tuple(map(int, row.split()))
            assert got == goal, (case, got, goal)
        print("with grant" if consent else "without grant", len(cases), "cases passed")
