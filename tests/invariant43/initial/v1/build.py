"""Generate a tiny instrumentation of the existing Goodboy learner. No compiler changes."""
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
root=Path(sys.argv[1]).resolve()
src=root/'tools/experience43/questions'
with TemporaryDirectory() as d:
    f=Path(d)/'old.boy'
    body=(src/'ask.boy').read_text().split('fn main()')[0]
    body=body.replace('fn arrange(','fn old_arrange(')
    if len(sys.argv)>3:
        assert sys.argv[3]=='trace'
        body=body.replace('calls:u32, word:str','calls:u32, word:str, trace:str').replace('0u,0u,"_");','0u,0u,"_","w");')
        body=body.replace('rows[count]=miss;','d.trace=d.trace+"."+show(miss);rows[count]=miss;')
        body=body.replace('+show(d.calls);','+show(d.calls)+" "+d.trace;')
    f.write_text(body)
    run([root/'build/goodboy','release',Path(sys.argv[2]).resolve(),f,src/'queue.boy',Path(__file__).resolve().with_name('path.boy')],check=True)
