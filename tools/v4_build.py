"""Separate frontend and whole-build CPU on the same Linux ARM64 installation."""
import argparse
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import json
import random
import resource
import shutil
import subprocess


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('old', type=Path)
    p.add_argument('current', type=Path)
    p.add_argument('old_jobs', type=Path)
    p.add_argument('current_jobs', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    kits = {'v03': args.old.resolve(), 'v04':args.current.resolve()}
    tasks = [('emit', 'v03'), ('build', 'v03'), ('emit', 'v04'), ('build', 'v04')]
    data = {f'{k}-{action}':[] for action,k in tasks}
    rng = random.Random(4131)
    with TemporaryDirectory() as temp:
        root=Path(temp)
        shutil.copytree(args.old_jobs,root/'v03')
        shutil.copytree(args.current_jobs,root/'v04')
        originals = {k:(root/k/'mix.boy').read_text() for k in kits}
        for lap in range(17):
            salt = rng.randrange(2000000001, 4000000000, 2)
            rng.shuffle(tasks)
            for action,k in tasks:
                before = originals[k]
                assert before.count('2654435761') == 1
                (root/k/'mix.boy').write_text(before.replace('2654435761',str(salt)))
                paths = sorted((root/k).glob('*.boy'))
                app = root / (k+'-dev')
                cmd = [kits[k], action] + ([app] if action == 'build' else []) + paths
                begin = cpu()
                result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, timeout=20)
                elapsed = cpu()-begin
                if lap:
                    count = len(result.stdout) if action=='emit' else app.stat().st_size
                    data[f'{k}-{action}'].append({'cpu_us': round(elapsed*1e6), 'size':count})
                if action == 'build':
                    x=13039
                    for i in range(137):
                        x = ((x ^ (x >> 13))*1597334677) & 0xffffffff
                        x = ((x ^ (x >> 15)) + (i ^ salt)) & 0xffffffff
                    answer=subprocess.check_output([app],input=b'mix 13039 137\n',timeout=5)
                    assert answer.strip()==f'{x:08x}'.encode()
    args.out.write_text(json.dumps(data,indent=1)+'\n')
    for key, rows in data.items():
        print(key, median(r['cpu_us'] for r in rows), 'us,', median(r['size'] for r in rows),'bytes')


if __name__ == '__main__':
    main()
