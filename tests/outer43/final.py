"""One independent replication using a sealed third-party pair of protocols."""
import judge,sys
from pathlib import Path
original=judge.cases
judge.worlds=['Z0','Z1','Z2']
judge.cases=lambda f,i:original(f,i+9)
if __name__=='__main__':judge.evaluate(Path(sys.argv[1]).resolve(),'RXY')
