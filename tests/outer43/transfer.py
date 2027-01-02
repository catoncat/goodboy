"""Retest on author V only. The protocol and independent verifier are unchanged."""
from pathlib import Path
import judge,sys
original=judge.cases
judge.worlds=['V0','V1','V2']
judge.cases=lambda f,i:original(f,i+6)
if __name__=='__main__':judge.evaluate(Path(sys.argv[1]).resolve(),'RX')
