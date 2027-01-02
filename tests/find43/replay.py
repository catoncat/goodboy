"""Rebuild the first compiler from the frozen overlay and check both rounds."""
from pathlib import Path
from tempfile import TemporaryDirectory
import functools, hashlib, os, shlex, shutil, subprocess, sys
import study, holdout, second
from study import R, T, E, INPUT, GB

def verify(path,compiler):
    for line in (E/path).read_text().splitlines():
        digest,filename=line.split(None,1)
        actual=R/filename
        if filename.startswith('compiler/'):actual=compiler/actual.name
        assert hashlib.sha256(actual.read_bytes()).hexdigest()==digest,actual
def launch(*args):
    subprocess.run(args,cwd=R,check=True,timeout=120)
def match(out,archive,files):
    for file in files:
        assert (out/file).read_bytes()==(archive/file).read_bytes(),file
def run(tmp):
    for version in ['v1','v2']:
        folder=tmp/version
        shutil.copytree(R/'compiler',folder)
        shutil.copytree(T/version,folder,dirs_exist_ok=True)
        (folder/'edge_loop.h').unlink()
        if version=='v1':
            for k in ['weighted.h','first_plan.h']:(folder/k).unlink()
            verify('freeze.sha256',folder)
            verify('stream-freeze.sha256',folder)
        else:verify('second-freeze.sha256',folder)
    verify('delivery.sha256',R/'compiler')
    cc=[*shlex.split(os.environ.get('CC','cc')),'-O2','-std=c11','-Wall','-Wextra','-Werror']
    frontend=tmp/'v1'
    lab=tmp/'lab'
    launch(*cc,'-I',frontend,T/'lab.c','-o',lab)
    launch(*cc,frontend/'frontend.c','-o',tmp/'goodboy-cc')
    shutil.copy2(frontend/'goodboy',tmp/'goodboy')
    (tmp/'goodboy').chmod(0o755)
    for key in ['include','lib']:(tmp/key).symlink_to(R/'build'/key,target_is_directory=True)
    holdout.GB=tmp/'goodboy'
    holdout.policies=functools.partial(study.policies,lab=lab)
    holdout.policies(tmp/'dev',study.dev(),holdout.VARIANTS)
    match(tmp/'dev',E/'development',['scores.csv','sources.boy'])
    for group in ['blind','future']:
        holdout.check(tmp,group)
        match(tmp/group,E/'first'/group,['scores.csv','answers.json','sources.boy'])
    # Avoid replaying the original 30-second timeout. Confirm why that
    # program fell back, then verify the same deep trace on today's build.
    before=study.command([holdout.GB,'check','--explain',INPUT/'heldstream/clearing.boy'])
    assert b'source: batch replay' in before.stderr
    # Preserve the second freeze separately from the packed emitter.
    v2=tmp/'v2'; delivery=second.GB
    launch(*cc,v2/'frontend.c','-o',v2/'goodboy-cc')
    (v2/'goodboy').chmod(0o755)
    for key in ['include','lib']:(v2/key).symlink_to(R/'build'/key,target_is_directory=True)
    second.GB=v2/'goodboy'
    earlier=tmp/'second';earlier.mkdir()
    second.check(earlier,'additional')
    match(earlier/'additional',E/'second/additional',['scores.csv','answers.json','test.boy'])
    launch(sys.executable,'-B',INPUT/'freshstream/test.py',second.GB)
    second.GB=delivery
    latest=tmp/'current';latest.mkdir()
    for group,archive in [('blind','revisit'),('future','revisit'),('additional','second')]:
        second.check(latest,group)
        match(latest/group,E/archive/group,['scores.csv','answers.json','test.boy'])
    for case,counters in [('heldstream/clearing',52),('freshstream/access',39),('freshstream/chiller',37),('freshstream/shuttle',0)]:
        src=INPUT/(case+'.boy')
        basic=study.command([GB,'check','--discovery=basic','--explain',src])
        now=study.command([GB,'check','--explain',src])
        assert b'source: batch replay' in basic.stderr
        goal=f'{counters} weighted states'.encode() if counters else b'source: batch replay'
        assert goal in now.stderr
    for task in ['heldstream/test','freshstream/test','auditplan/test','intent/first_test','abuse/adversary','langtest/check','diff/diff']:
        extra=['--release','--count','64','--seed','731'] if task=='diff/diff' else []
        launch(sys.executable,'-B',INPUT/(task+'.py'),GB,*extra)
    launch(sys.executable,'-B',INPUT/'auditlinear/check.py')
    launch('sh',INPUT/'proof/replay.sh')
    launch('sh',T/'stream.sh')
    launch('sh',R/'tests/native43/discovery.sh')
    print('Reproduced frozen scores and checked current executables against independent results.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Checks require normal Python assertion mode')
    with TemporaryDirectory() as tmp:run(Path(tmp))
