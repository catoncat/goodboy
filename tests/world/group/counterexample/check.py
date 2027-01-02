"""Find unsupported exclusions in the native simulator and replay the exact calls."""
from pathlib import Path
import argparse
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EX = ROOT / "examples"
EXPECTED = {180: ('found 4 19', 'reduced 47 60 3 92 114 115', 'split 19 94 7'),
            4096: ('found 3 38', 'reduced 36 133 4 96 98 99 115', 'split 38 210 8')}


def check(compiler, full):
    rows = ["seed mode limit queries row"]
    with tempfile.TemporaryDirectory() as tmp:
        rules = Path(tmp) / "market.boy"
        exe = Path(tmp) / "search"
        for limit, (found, reduced, split) in EXPECTED.items():
            rules.write_text((EX / 'delta_union.boy').read_text().replace('limit 180u', f'limit {limit}u'))
            subprocess.run([compiler, "release", exe, rules, EX / "delta_trials.boy",
                            EX / "refute.boy"], check=True)
            match, pair = subprocess.check_output([exe, "guided", "0", "settle", "split"],
                                                  text=True).splitlines()
            assert match == found and pair.startswith(split + " ")
            if limit == 4096:
                assert (HERE / 'pair.in').read_text().splitlines() == [match, pair]
            audit = subprocess.check_output([exe, "guided", "0", "settle", "shrink"],
                                            text=True).splitlines()
            assert found in audit and reduced == audit[-1]
            assert sum('|' in row for row in audit) == int(reduced.split()[1])
            print(limit, found, reduced, split)
            if not full:
                continue
            for i in range(1, 13):
                seed = str(i * 104729)
                for mode in ['guided', 'mix', 'sparse', 'fair']:
                    line = subprocess.check_output([exe, mode, seed, "settle"], text=True)
                    result, n, *hit = line.split()
                    assert result in ('found', 'unknown') and int(n) <= 8
                    rows.append(f"{seed} {mode} {limit} {n} {hit[0] if hit else '-'}")
    if full:
        assert rows == (HERE / "questions.in").read_text().splitlines()
        print('96 search runs matched')


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('compiler', nargs='?', default=ROOT / 'build/goodboy')
    ap.add_argument('--full', action='store_true')
    options = ap.parse_args()
    check(options.compiler, options.full)
