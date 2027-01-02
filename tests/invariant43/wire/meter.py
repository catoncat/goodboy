"""Instrument logical bit-source visits only, leaving the shipped law unchanged."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run, check_output
import sys,time
g,src,queue,course=map(lambda x:Path(x).resolve(),sys.argv[1:])
here=Path(__file__).resolve().parent
wire=(here.parents[2]/'tools/invariant43/wire.boy').read_text().replace('wire_witness(x:u32,y:u32)','wire_witness(x:u32,y:u32,bill:[u32])')
wire=wire.replace('wire_witness(x,y)','wire_witness(x,y,bill)')
wire=wire.replace('each b in 2u {','bill[0u]=bill[0u]+8u;\n        each b in 2u {')
wire=wire.replace('wire_transform(x:u32,ops:[u32])','wire_transform(x:u32,ops:[u32],bill:[u32])')
wire=wire.replace('each j in 6u {r=r|','bill[1u]=bill[1u]+1u;\n    each j in 6u {\n        if ops[j]<8u {bill[2u]=bill[2u]+1u;}\n        r=r|')
wire=wire.replace('wire_transform(input,ops)','wire_transform(input,ops,bill)')
wire=wire.replace('let tests=new','let bill=new u32[3u];\n    let tests=new')
wire=wire.replace('return image;', 'print("pair raw transitions "+show(bill[0u])+" candidates tested against worlds "+show(bill[1u])+" raw button sources "+show(bill[2u]));return image;')
with TemporaryDirectory()as d:
    d=Path(d)
    p=d/'meter.boy'
    p.write_text(wire)
    s=d/'measure'
    run([g,'release',s,p,here/'harness.boy',src,queue],check=True)
    raw=check_output([s],input=course.read_bytes()).decode().splitlines()
    print(raw[0]);print(raw[-1])
    exe=d/'ask'
    run([g,'release',exe,here.parents[2]/'tools/invariant43/wire.boy',here/'harness.boy',src,queue],check=True)
    data=course.read_bytes()
    for j in range(3):
        t=time.perf_counter_ns()
        trial=check_output([exe],input=data)
        print('plain full course + four seeds + identity control ms', round((time.perf_counter_ns()-t)/1e6,2))
        assert trial.decode().splitlines()==raw[1:]
