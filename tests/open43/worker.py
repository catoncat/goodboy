"""Only a query pipe reaches the learner. No table, family, task index or evaluation."""
import sys,runpy
agent=runpy.run_path(sys.argv[1])['learn']
def solve():
    taken={}
    stages=[24,48,96]
    def ask(x):
        assert type(x)==int and 0<=x<=255 and x not in taken
        assert stages and len(taken)<stages[0]
        print(x,flush=True)
        y=int(input());taken[x]=y
        return y
    def emit(table,use,note):
        a=bytes(table)
        assert len(taken)==stages.pop(0) and len(a)==256 and max(a)<4
        assert all(a[x]==y for x,y in taken.items()) and type(use)==bool
        assert isinstance(note,str) and len(note)<=180
        print('=',int(use),''.join(map(str,a)),note.replace('\n',' ').replace('\r',' '),flush=True)
    agent(ask,emit)
    assert not stages
    print('.',flush=True)
for line in sys.stdin:
    assert line.strip()=='?'
    solve()
