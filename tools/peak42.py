"""Report only the grouped Peak axis for independent runs under engine/clock.c.

Feed JSON from tools/duel.py. This is a release-only check, not a contest.
"""
import json
import sys
from statistics import median
from pathlib import Path
from v42_report import load, peak

def report(data):
    groups = list(load('field.json')['groups'].values())
    jobs = [j for group in groups for j in group]
    count = data['rounds']
    print(f"{data['seconds']} seconds per job, {count} rounds. Times in microseconds.")
    for name, stats in data['results'].items():
        assert set(stats) == {'start', *jobs}
        assert all(len(stats[j]) == count for j in jobs)
        assert all(r['count'] >= 24 for j in jobs for r in stats[j])
        samples = [{j:round(stats[j][rnd]['ns']) for j in jobs} for rnd in range(count)]
        print(f"{name:14s}  grouped Peak {peak(groups,samples):.2f}   per round",
              *(f"{peak(groups,[sample]):.2f}" for sample in samples))
    print(f"{'job':14s}", *(f"{name:>11s}" for name in data['results']))
    for j in jobs:
        print(f'{j:14s}', *(f"{median(r['ns'] for r in stats[j])/1000:11.2f}"
                             for stats in data['results'].values()))

if __name__ == '__main__':
    report(json.loads(Path(sys.argv[1]).read_bytes()))
