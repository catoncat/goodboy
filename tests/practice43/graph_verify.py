"""Exercise raw graph strategies and fail if any graph work escapes billing."""
import differential as checker
from differential import *
checker.ENTRY="""
fn exerciser(j:u32) -> int {
    let c=ap_new(problem());
    c.count[0u].share=j!=20u;
    let root=ap_initial(c);
    let result=ap_trial(c,root,j,new u32[1u]);
    let x=c.count[0u];
    if j>=21u {
        if x.graphSeeds!=x.states+len(c.nodes[root].points) { panic("seed discrepancy"); }
        if x.forwardStates+x.reverseStates>x.expanded { panic("expansion discrepancy"); }
        if x.forwardVisits+x.reverseVisits>x.inspected { panic("edge discrepancy"); }
        if x.graphSeeds+x.forwardVisits+x.reverseVisits>x.work { panic("budget discrepancy"); }
        if x.forwardSteps>x.misses || x.forwardSteps!=x.forwardVisits { panic("rule discrepancy"); }
        if x.forwardVisits!=x.forwardStates*c.p.actions { panic("incomplete graph"); }
        if len(x.dist)!=4097u { panic("missing completed table"); }
    } else {
        if x.graphSeeds!=0u || len(x.dist)!=0u { panic("legacy graph cost"); }
    }
    return ap_finish(c,root,result,false);
}
fn main() -> int {
    each i in argc()-6u {
        let memory=arg(6u+i);
        var j=20u;
        if memory!="old" { j=ap_pair(memory,2u); }
        let status=exerciser(j);
        print("=== "+show(status));
    }
    return 0;
}
"""
if __name__=='__main__':
    checker.check(1500,[*range(20),*range(21,26)])
