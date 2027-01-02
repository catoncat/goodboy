"""One change at a time relative to the selected policy."""
from pressure import generate
def variant():
    s=generate().replace('mode!="noGap"','mode!="noGap" && mode!="bare"')
    s=s.replace('mode=="rush" || owes+8u>=extra','mode!="main" || owes+8u>=extra')
    s=s.replace('mode!="noDuel"','mode!="noDuel" && mode!="bare"')
    s=s.replace('mode!="noBill"','mode!="noBill" && mode!="bare"')
    return s
if __name__=='__main__': print(variant(),end='')
