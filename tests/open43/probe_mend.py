"""A separate test after opening all earlier suites. No reclassification of blind runs."""
from audit import *
def candidates():
    return {'ship':([BUILD/'goodboy-inquire'],'?'),'direct':([BUILD/'open-mend'],'list'),'adapt':([BUILD/'open-mend'],'?')}
def scenarios():
    base=decode(next(r['proposal']for r in traces(E/'final') if r['task']=='70' and r['method']=='ship' and r['step']=='96'))
    return [('single',bytes(y^int(x==i) for x,y in enumerate(base))) for i in range(256)]
def devcases(d):
    evaluate(d,scenarios()+collect('IJK'),candidates(),False)
if __name__=='__main__':devcases(Path(sys.argv[1]))
