"""No answers or task identifiers enter an independent solver's address space."""
import sys,runpy
probe=runpy.run_path(sys.argv[1])['probe']
def ask(x):
    assert type(x) is int and 0<=x<=255
    print(x,flush=True)
    return int(input())
for line in sys.stdin:
    assert line.strip()=='?'
    probe(ask)
    print('.',flush=True)
