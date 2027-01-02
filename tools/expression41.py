"""Measure candidate source with upstream rules. Freeze all other axes at v4."""
import argparse
from pathlib import Path
import sys

from ladder import roster
from project import aggregate
from v3_report import B, G, T, load
from v4_report import scenario

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fighter', nargs='?', type=Path, default=ROOT/'fighters/goodboy')
    parser.add_argument('--upstream', type=Path, default=ROOT/'build/repos/leaderboards')
    args = parser.parse_args()
    sys.path.insert(0, str(args.upstream.resolve()))
    from engine import code

    contest = load('v4/contest.json')
    source = load('field.json')
    ref = load('v3/tas7.json')
    assert contest['rules'] == ref['rules'] and contest['code']['tas'] == ref['code']['tas']
    groups = list(source['groups'].values())
    local = {k: aggregate(contest, groups, k) for k in (B, G, T)}
    for key, title in ((B, '0.3'), (G, '0.4'), (G, 'candidate source only')):
        if title == 'candidate source only':
            measured = code.measure(args.fighter.resolve())
            print('Changes by job', measured['changes'])
            contest['code']['goodboy'] = measured
            local[key] = aggregate(contest, groups, key)
        print('Tokens, compression ratio, changes', local[key][0])
        scenario(title, key, local, roster(source), aggregate(ref, groups, T),
                 load('v4/sizes.json'))


if __name__ == '__main__':
    main()
