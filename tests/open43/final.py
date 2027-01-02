"""One cold evaluation over independent holdouts, with no model in the loop."""
from judge import *
def candidates():
    items={'ship':([BUILD/'goodboy-inquire'],'?'),'nearest':(pw(T/'simple.py'),'?'),
           'subset':(pw(T/'subset.py'),'?'),'native':([BUILD/'open-first'],'?'),
           'mixed':([BUILD/'open-edit'],'?'),'duel':([BUILD/'open-edit'],'duel')}
    for m in ('bare','noBill','noGap','noDuel','rush'):
        items[m]=[BUILD/'open-control'],m
    for key in 'ABCDEF':items[key]=pw(E/key/'policy.py'),'?'
    return items
if __name__=='__main__':evaluate(Path(sys.argv[1]),collect('IJK'),candidates())
