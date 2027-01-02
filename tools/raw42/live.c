// Compiled in the same translation unit as the frozen solver. No link-time
// inlining into the producer. Discard and resume see exactly the same input.
#ifdef GB_TRACE
static uint64_t steps[8];
#define NOTE(i,x) (steps[i]+=(x))
#else
#define NOTE(i,x) ((void)0)
#endif

static unsigned parents(GBRoute old,GBPass d) {
    uint32_t bits=d.mask<<d.from;
    unsigned flags=0;
    for (unsigned j=0;j<old.count;j++) {
        if (bits&(old.lane[j].mask<<old.lane[j].from)) flags|=1u<<j;
    }
    return flags;
}
// A route is a continuation. Among equally short covers, prefer edges
// derivable from a single earlier histogram over any that require a replay.
static GBRoute continuation(uint32_t mask,GBRoute old) {
    unsigned bit[32],len=0,prev[33],cost[33]={0};
    for (uint32_t m=mask;m;m&=m-1) bit[len++]=(unsigned)__builtin_ctz(m);
    for (unsigned j=1;j<=len;j++) {
        cost[j]=UINT32_MAX;
        for (unsigned i=j;i>0;i--) {
            unsigned span=bit[j-1]-bit[i-1]+1;
            if (span>11) break;
            unsigned p=parents(old,(GBPass){bit[i-1],(1u<<span)-1});
            unsigned value=cost[i-1]+65536u+((p&(p-1))?8192u:0u)+(1u<<span);
            if (value<cost[j]) { prev[j]=i-1; cost[j]=value; }
        }
    }
    GBRoute p={0};
    p.count=cost[len]>>16;
    if (p.count>3) abort();
    for (unsigned k=p.count;k;k--) {
        unsigned i=prev[len],span=bit[len-1]-bit[i]+1;
        p.lane[k-1]=(GBPass){bit[i],(1u<<span)-1u};
        len=i;
    }
    if (!gb_valid(p,mask)) abort();
    return p;
}

static uint32_t gb_mask(GBRoute p) {
    uint32_t m=0;
    for (unsigned j=0;j<p.count;j++) m|=p.lane[j].mask<<p.lane[j].from;
    return m;
}

int gb_begin(GBWork *s,const uint32_t *k,uint32_t n,unsigned how) {
    uint32_t min=k[0],max=k[0],v=0;
    unsigned up=0,down=0;
    for (unsigned i=1;i<64;i++) {
        v|=k[i]^k[0]; up|=k[i]>k[i-1]; down|=k[i]<k[i-1];
        if (min>k[i]) min=k[i];
        if (max<k[i]) max=k[i];
    }
    uint64_t w=(uint64_t)max-min+1;
    if (!up || !down || (w<=262144 && w<=8ull*n)) { NOTE(7,n); return 0; }
    s->base=k[0];
    s->plan=gb_route(v,1);
    if (!gb_valid(s->plan,v)) abort();
    s->covered=gb_mask(s->plan);
    NOTE(0,64);
    if (how!=GB_WATCH) {
        for (unsigned j=0;j<s->plan.count;j++) memset(s->bins[j],0,(s->plan.lane[j].mask+1)*4u);
        for (unsigned i=0;i<64;i++) gb_accept(s,k,i,k[i],how);
        NOTE(1,64);
    }
    return 1;
}

// When a new bit starts varying, each old digit is a marginal distribution.
// Projecting one marginal is exact. Combining two marginals is not. Only
// re-read the prefix for lanes whose joint distribution was not retained.
void gb_expand(GBWork *s,const uint32_t *k,uint32_t i,uint32_t x,unsigned how) {
    uint32_t mask=s->covered|(s->base^x);
    GBRoute p=how==GB_REPLAN?gb_route(mask,1):continuation(mask,s->plan);
    NOTE(2,1);
    if (how!=GB_WATCH) {
        uint32_t dst[3][2048];
        for (unsigned j=0;j<p.count;j++) {
            GBPass d=p.lane[j];
            unsigned par=parents(s->plan,d);
            memset(dst[j],0,(d.mask+1)*4u);
            if (how==GB_RESTART || (par&(par-1))) {
                for (uint32_t b=0;b<i;b++) dst[j][gb_digit(d,k[b])]++;
                NOTE(3,i);
            } else if (!par) {
                dst[j][gb_digit(d,s->base)]=i;
                NOTE(4,i);
            } else {
                unsigned src=(unsigned)__builtin_ctz(par);
                GBPass a=s->plan.lane[src];
                uint32_t fill=s->base&~(a.mask<<a.from);
                for (uint32_t b=0;b<=a.mask;b++)
                    dst[j][gb_digit(d,fill|(b<<a.from))]+=s->bins[src][b];
                NOTE(4,i);
            }
        }
        for (unsigned j=0;j<p.count;j++) memcpy(s->bins[j],dst[j],(p.lane[j].mask+1)*4u);
    }
    s->plan=p;
    s->covered=gb_mask(p);
}

void gb_done(GBWork *s,const uint32_t *k,uint32_t n,uint32_t *ids,uint32_t rev,unsigned how) {
    unsigned keep=how!=GB_WATCH && how!=GB_DISCARD;
    if (!keep) { NOTE(5,n); }
    NOTE(6,s->plan.count);
    if (!gb_resume(k,n,ids,rev,s->covered,6,s->plan,s->bins,keep)) abort();
}
