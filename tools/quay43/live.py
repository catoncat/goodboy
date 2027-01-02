"""Transport only. A single process stays alive while its request is answered."""
from pathlib import Path
import argparse,json,subprocess,sys,math,tempfile,time
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
note='到寄挂号信的柜台找我，我在盖今天的邮戳。'
def run(app, online, audit):
    course=(ROOT/'tests/quay43/course.tsv').read_text().splitlines()
    row=f'41 live 2 3 0 0 2 1 - 0 {note}'
    with subprocess.Popen([app],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=1) as town:
        town.stdin.write('\n'.join([str(len(course)),*course,row])+'\n')
        town.stdin.flush()
        for raw in town.stdout:
            print(raw,end='',flush=True)
            if raw.startswith('ask\t'):
                cmd=[sys.executable,'-B',str(HERE/'advise.py')]
                if online: cmd.append('--live')
                if audit: cmd+=['--audit',str(audit)]
                start=time.monotonic()
                result=subprocess.run(cmd,input=raw,capture_output=True,text=True)
                # One game minute per started 60 seconds of wall time.
                lag=min(60,math.ceil((time.monotonic()-start)/60))
                response=result.stdout.strip() if result.returncode==0 else '-'
                if result.stderr: print(result.stderr, file=sys.stderr,end='')
                print('reply',response,lag,sep='\t',flush=True)
                town.stdin.write(f'{response} {lag}\n')
                town.stdin.flush()
            if raw.startswith('end\t'): break
        town.stdin.close()
        if town.wait(timeout=5): raise SystemExit('world did not complete')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('app',type=Path)
    p.add_argument('--live',action='store_true',help='send the fictional note above to Codex')
    p.add_argument('--audit',type=Path,help='new file for the redacted transport receipt')
    a=p.parse_args()
    if a.audit and a.audit.exists():p.error('choose an unused path')
    run(a.app.resolve(),a.live,a.audit)
