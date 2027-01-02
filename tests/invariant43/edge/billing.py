"""No private test data. Run python3 -B billing.py <compiled invariant binary>."""
from pathlib import Path
from subprocess import check_output
import sys

exe = Path(sys.argv[1]).resolve()
def run(line, *args):
    return check_output([exe,*map(str,args)],input=line+'\n',text=True,timeout=30).splitlines()
def chain(conflict):
    n,m=64,12
    edge=[min(63,max(2 if conflict else 1,i+1)) for i in range(n)]
    goal=([62,63]+[n]*62) if conflict else [63]+[n]*63
    return ' '.join(map(str,[n,m]+list(range(n))*11+edge+goal))
def main():
    small='4 2 0 1 2 3 0 1 2 3 2 3 4 4'
    course=next(r for r in run(small,'learn') if r.startswith('course '))
    print('billing',course)
    print('small clash',run(small,289,50000))
    bad=[]
    if int(course.split()[-1])>10**8:bad.append('training bill')
    for collision in (False,True):
        line=chain(collision)
        for k in (289,304):
            for cap in (16384,50000,2000000):
                report=run(line,k,cap)[0]
                word,reads=report.split()[:2]
                print('clash',int(collision),'slot',k,'cap',cap,'result',report)
                if int(reads)>cap or int(cap)<90000 and word!='?':
                    bad.append((collision,k,cap,report))
    if bad: raise ValueError(bad)
if __name__=='__main__':main()
