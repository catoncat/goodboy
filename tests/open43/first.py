from judge import *
def first(d):
    candidates={'nearest':(pw(T/'simple.py'),'?'),'subset':(pw(T/'subset.py'),'?')}
    for name,s in [('local','local'),('fixed','fixed'),('native','?')]:
        candidates[name]=[BUILD/'open-first'],s
    for name in 'ABCDEF':candidates[name]=pw(E/name/'policy.py'),'?'
    evaluate(d,collect('GH'),candidates)
if __name__=='__main__':first(Path(sys.argv[1]))
