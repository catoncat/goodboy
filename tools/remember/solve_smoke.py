"""Rebuild the six programs through the automatic entry, away from timing data."""
import json, subprocess, tempfile
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
E=ROOT/'evidence/memory'
CLI=ROOT/'tools/goodboy-solve'

def check(cond,message):
    if not cond:raise RuntimeError(message)

def main():
    cases=json.loads((E/'fresh.json').read_bytes())['cases']
    with tempfile.TemporaryDirectory(prefix='goodboy-offline-') as folder:
        tmp=Path(folder)
        for name,record in cases.items():
            dst=tmp/name
            run=subprocess.run([CLI,HERE/f'holdouts/{name}.py',dst],capture_output=True)
            check(run.returncode==0,run.stderr)
            state=json.loads((dst/'state.json').read_bytes())
            check(state['method']==record['method'],'different method')
            code=(dst/'program.boy').read_bytes()
            check(sha256(code).hexdigest()==record['product']['source'],'different emitted source')
            print(name,state['method'],state['checks'],'short inputs, identical source',flush=True)
        contract=tmp/'parcels'
        subprocess.run([CLI,ROOT/'tests/parcels.future',contract],check=True,capture_output=True)
        check((contract/'program.boy').read_bytes()==(E/'learned-parcels.boy').read_bytes(),'parcel code')
        answer=subprocess.check_output([ROOT/'tools/goodboy-future','run',contract],
            input=b'[{"weight":1},{"weight":3},{"weight":2}]\n')
        check(json.loads(answer)==[{'total':16}],'parcel value')
        check(subprocess.run([CLI,ROOT/'tests/parcels.future',contract],capture_output=True).returncode,'overwritten')
        print('parcel source matches, total 16, refused existing directory')

if __name__=='__main__':main()
