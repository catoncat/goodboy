"""Reproduce stable rank ablations. The compiled probe is temporary."""
import argparse
import csv
from pathlib import Path
import statistics as stats
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['run','split','shape','n','width','reverse','seed','answer','stream','proof',
          'guard','eager','splitbins','inward']


def affine_probe(out,repeats):
    with tempfile.TemporaryDirectory() as d, out.open('w', newline='') as f:
        exe=Path(d)/'affine'
        subprocess.run(['cc','-std=c11','-O3','-Wall','-Wextra','-Werror','-pedantic',
                        ROOT/'tools/proven3_affine.c',ROOT/'runtime/order.c','-o',exe], check=True)
        for run in range(repeats):
            rows=csv.DictReader(subprocess.check_output([exe],text=True).splitlines())
            if not run:
                writer=csv.DictWriter(f,fieldnames=['run',*rows.fieldnames])
                writer.writeheader()
            for row in rows:
                writer.writerow({'run':run,**row})


def affine_summary(rows):
    print("Group           cases  old/us  one/us  two/us four/us eight/us   old/four   one/four")
    def report(label, group):
        batches = [[r for r in group if r['run']==run] for run in sorted({r['run'] for r in group})]
        print(f"{label:18s} {len(batches[0]):2d}",end='')
        for tag in ('legacy','one','two','four','eight'):
            print(f" {stats.median(float(r[tag]) for r in group):7.2f}",end='')
        for tag in ('legacy','one'):
            ratios=[stats.geometric_mean(float(r[tag])/float(r['four']) for r in batch)
                    for batch in batches]
            print(f" {stats.median(ratios):10.4f}",end='')
        print()
    for n in dict.fromkeys(r['n'] for r in rows if r['split']!='public'):
        group=[r for r in rows if r['n']==n]
        report(group[0]['split']+'/'+n,group)
    for rev in ('0','1'):
        report('public rev='+rev,[r for r in rows if r['split']=='public' and r['rev']==rev])


def probe(out, repeats):
    with tempfile.TemporaryDirectory() as d, out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        exe = Path(d)/'probe'
        subprocess.run(['cc','-std=c11','-O3','-Wall','-Wextra','-Werror','-pedantic',
                        ROOT/'tools/proven3.c',ROOT/'runtime/order.c','-o',exe], check=True)
        for mode in ('train','test','arena'):
            for run in range(repeats):
                data = subprocess.check_output([exe,mode], text=True)
                for row in csv.DictReader(data.splitlines()):
                    writer.writerow({'run':run, **row})


def summarize(rows):
    def section(label, group):
        per_run = [[r for r in group if r['run']==run] for run in sorted({r['run'] for r in group})]
        print(f"{label:24s} {len(per_run[0]):4d}", end='')
        for p in ('proof','guard','eager','splitbins','inward'):
            if not group[0][p]:
                break
            gain = [stats.geometric_mean(float(r['stream']) / float(r[p]) for r in batch)
                    for batch in per_run]
            print(f' {stats.median(gain):9.4f}', end='')
        print()
    print('Group                    cases     proof     guard     eager splitbins    inward')
    for split in ('train','test'):
        data = [r for r in rows if r['split']==split]
        def group(shape, dense=True):
            return [r for r in data if r['shape'] in shape and (int(r['width'])<=int(r['n']))==dense]
        section(split+' dense uniform',group(['uniform']))
        section(split+' ordered',group(['constant','up','down']))
        section(split+' sparse',[r for r in data if int(r['width'])>int(r['n'])])
        for shape in ('hot','grouped','switch','local','mix','burst','bias','start_hot','late_hot'):
            if subset := group([shape]):
                section(split+' '+shape,subset)
        section(split+' all',data)
    for rev in ('0','1'):
        data = [r for r in rows if r['split']=='official' and r['reverse']==rev]
        section('public rev='+rev,data)
        for run in sorted({r['run'] for r in data}):
            subset = [r for r in data if r['run']==run]
            gain = stats.geometric_mean(float(r['stream']) / float(r['proof']) for r in subset)
            med = [stats.median(float(r[k]) for r in subset) for k in ['stream','proof']]
            print(f'  run {run}: {med[0]:.2f} -> {med[1]:.2f} us, paired {gain:.4f}x')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv',type=Path)
    ap.add_argument('--repeat',type=int,default=3)
    ap.add_argument('--read',action='store_true')
    ap.add_argument('--affine',action='store_true')
    args = ap.parse_args()
    if not args.read:
        (affine_probe if args.affine else probe)(args.csv,args.repeat)
    with args.csv.open() as f:
        (affine_summary if args.affine else summarize)(list(csv.DictReader(f)))
