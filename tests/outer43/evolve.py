"""Compose the second research version without modifying the frozen parent."""
from pathlib import Path
T=Path(__file__).resolve().parent
E=T.parents[1]/'evidence/outer43'
def create():
    src=(E/'agents/R/agent.py').read_text()
    assert src.count('def compile_model(m):')==1
    s=src.replace('def compile_model(m):','def original_compile(m):')
    # When the original solver could only go forward, give the new search
    # the same 9,000 local expansions. Retain 19,000 on old reversible cases.
    s=s.replace('def search(ops,start,goal):','def search(ops,start,goal):')
    s=s.replace('fuel=19000 if can else 9000','fuel=9000 if not can or any(getattr(b,"new",False) for f,b in ops) else 19000')
    extra=(T/'eliminate.py').read_text().replace('    return back\n','    back.new=True\n    return back\n')
    return s+'\n'+extra
if __name__=='__main__':print(create(),end='')
