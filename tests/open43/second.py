from judge import *
def candidates():
    return {m:([BUILD/'open-edit'], '?' if m=='mixed' else m) for m in ('shift','words','fixed','duel','mixed')}
if __name__=='__main__':evaluate(Path(sys.argv[1]),collect('GH'),candidates(),old=False)
