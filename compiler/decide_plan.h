// The caller checks 1..6 facts, 1..12 actions and positive probe prices.
// Each state uses two bits per fact: 0 open, 1 false, 2 true, 3 sealed.
// Sealed facts still vary across worlds. They cannot be asked about.
static unsigned char *gb_decide_plan(int nf, int na, const uint64_t *truth,
                                     int nq, const int *order, const int *cost) {
    const int worlds=1<<nf, states=1<<(2*nf);
    uint64_t yes[6]={0};
    for (int w=0;w<worlds;++w)
        for (int f=0;f<nf;++f)
            if (w & (1<<f)) yes[f]|=UINT64_C(1)<<w;

    // Minimize (worlds without a certified action, total price) in that
    // order. The second component is at most 64 * 15, so child scores
    // add exactly with this radix. Scratch space is reused per declaration.
    enum { UNRESOLVED=1024 };
    unsigned char *plan=take(16u*states);
    unsigned *score=malloc(16u*states*sizeof *score);
    if (!score) { perror("goodboy: decide"); exit(1); }

    // An answer replaces a 00 pair with 01 or 10. Both children therefore
    // have larger state indices and are already solved for every budget.
    for (int s=states-1;s>=0;--s) {
        uint64_t live=UINT64_MAX>>(64-worlds);
        int count=worlds;
        for (int f=0;f<nf;++f) {
            int v=(s>>(2*f)) & 3;
            if (v==1 || v==2) {
                live &= v==1 ? ~yes[f] : yes[f];
                count/=2;
            }
        }
        int act=0;
        for (int a=0;a<na;++a)
            if (!(live & ~truth[a])) { act=a+1; break; }
        for (int b=0;b<16;++b) {
            unsigned best=act ? 0 : count*UNRESOLVED;
            int pick=act;
            if (!act) for (int j=0;j<nq;++j) {
                int bit=1<<(2*order[j]), left=b-cost[j];
                if (left<0 || (s & (3*bit))) continue;
                unsigned candidate=count*cost[j]
                    + score[(s+bit)*16+left] + score[(s+2*bit)*16+left];
                // Strict improvement preserves source order on equal bids.
                if (candidate<best) { best=candidate; pick=16+order[j]; }
            }
            score[s*16+b]=best;
            plan[b*states+s]=(unsigned char)pick;
        }
    }
    free(score);
    return plan;
}
