"""Estimate six-axis results using relative costs in a paired, offline Linux run."""
import json
from pathlib import Path
from argparse import ArgumentParser
from ladder import ladder, roster
from project import aggregate, costs, project, limits, MIB

def calibrate(snapshot, recording, disk):
    field = roster(snapshot)
    initial, _ = ladder(field)
    if [(key, skin, round(score, 1)) for key, (_, score, skin) in initial.items()] != [
            (x['id'], x['skin'], x['score']) for x in snapshot['ladder']]:
        raise ValueError('The scoring model no longer reproduces this ladder')
    champ = initial['tas'][2]
    actual = next(s['parts'] for f in snapshot['fighters'] for s in f['skins'] if s['id'] == champ)
    groups = list(snapshot['groups'].values())
    a, b = (aggregate(recording, groups, s) for s in ('racce-native', champ))
    # Source is measured directly. Scale times and RSS against the same TAS build.
    # Use differences in actual file sizes so the same platform overhead stays on both sides.
    guess = [a[0]]
    for axis in range(1, 5):
        guess.append([max(1 if axis == 4 else 0, ref * r / t)
                      for r, t, ref in zip(a[axis], b[axis], actual[axis], strict=True)])
    guess.append([ref + (disk['racce-'+k] - disk['tas-'+k]) / MIB
                  for ref, k in zip(actual[5], ['app', 'dev'], strict=True)])
    print('Offline estimate only. Anchor:', champ, snapshot['measured']['date'],
          'verified published scores:', len(field))
    for label, vals in [('Racce local', a), ('TAS local', b), ('TAS public', actual), ('Racce model', guess)]:
        print(label, [[round(x, 4) for x in axis] for axis in vals])
    row = costs(guess)
    print('scenario                  Racce    TAS   duel   rank   peak ms')
    for label, dev, start, peak, mem in [
            ('relative transfer', 1, 1, 1, 1), ('peak +25%', 1, 1, 1.25, 1),
            ('peak +50%', 1, 1, 1.5, 1), ('peak x2', 1, 1, 2, 1),
            ('dev & startup time +50%', 1.5, 1.5, 1, 1),
            ('all times +25%, RSS +10%', 1.25, 1.25, 1.25, 1.10),
            ('all times +50%, RSS +10%', 1.5, 1.5, 1.5, 1.10)]:
        scaled = [row[0], row[1]*dev, row[2]*(start*mem)**.5, row[3]*peak, row[4]*mem, row[5]]
        ranked, duel = project(field, scaled)
        rank, score, _ = ranked['racce']
        print(f'{label:25} {score:5.2f}  {ranked["tas"][1]:5.2f}  {duel:5.2f}    {rank:2}   {scaled[3]:7.3f}')
    print('Peak ceiling in ms, other costs fixed [first place, duel win]:',
          [round(v, 3) if v else None for v in limits(field, row, snapshot['draw'])])

if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('recording', type=Path)
    parser.add_argument('disk', type=Path)
    parser.add_argument('--field', type=Path, default=Path('evidence/field.json'))
    args = parser.parse_args()
    calibrate(json.loads(args.field.read_text()), json.loads(args.recording.read_text()),
              {k: int(v) for k, v in map(str.split, args.disk.read_text().splitlines())})
