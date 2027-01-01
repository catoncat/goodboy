// Learn a shorter construction schedule from collisions. The functions here
// receive no exam, target values, answers or reference implementation.
enum { ES_SIDE=57,ES_POINTS=3249,ES_TOTAL=128+6*ES_PAIRS,ES_LIMIT=640 };
typedef struct {
    char expr[12];
    int slot,op;
    int64_t sample[12];
} EsLine;
typedef struct { int a,b; unsigned rank; } EsQuestion;
static uint32_t es_random(uint32_t *s){
    *s=*s*1664525u+1013904223u;return *s;
}
static int es_earlier(const void *aa,const void *bb){
    const EsQuestion *a=aa,*b=bb;
    return a->rank==b->rank?a->a-b->a:a->rank<b->rank?-1:1;
}
static KSearch *es_engine(void){
    KSearch *e=calloc(1,sizeof *e);
    if(!e)ob_fail("out of memory");
    for(int j=0;j<4;j++)e->terms[j].expr[0]="xy01"[j];
    for(int j=0;j<KEX;j++)e->terms[3].v[j]=1;
    e->budget=KLIMIT;
    return e;
}
// Build a real search prefix with no attainable goal. The plan can only
// fire when every base expression and all ranking counts match it exactly.
static int es_catalog(const EsMemory *memory,EProgram *plan,EsLine *all) {
    KSearch *e=es_engine();
    for(int j=0;j<KEX;j++){
        int a=j%4+1,b=j%5+7;
        e->terms[0].v[j]=j<8?((j&2)?-1:1)*((j&1)?a:b):j==8?0:j==9?-3:5;
        e->terms[1].v[j]=j<8?((j&4)?-1:1)*((j&1)?b:a):j==8?3:j==9?0:j==10?5:-5;
        e->goal.v[j]=1000000000;
    }
    EsChoice c[128];
    int nc=es_stem(memory,e,c,&plan->first);
    if(k_stop(e)||!nc||e->n>128)ob_fail("could not form a search prefix");
    plan->stats=*memory;plan->end=e->n;
    int n=e->n;
    for(int i=0;i<n;i++){
        if(strlen(e->terms[i].expr)>=8)ob_fail("base word too long");
        strcpy(plan->words[i],e->terms[i].expr);
        strcpy(all[i].expr,e->terms[i].expr);all[i].slot=-1;
    }
    int at=0;
    for(int i=0;i<nc&&i<ES_BRANCH;i++)for(int j=-4;j<=i;j++,at++){
        int l=c[i].id,r=j<0?j+4:c[j].id;
        for(int k=0;k<6;k++){
            if((l==r&&k>1)||((l==2||r==2)&&k<2)||((l==3||r==3)&&k==0))continue;
            char tmp[KLEN];
            if(!k_join(tmp,es_ops6[k],plan->words[l],plan->words[r])||
               strlen(tmp)>=sizeof all[n].expr)ob_fail("bad instruction");
            strcpy(all[n].expr,tmp);
            all[n].slot=at;all[n].op=k;n++;
        }
    }
    free(e);
    return n;
}
static int64_t es_value(const char *s,int at){
    int ok=1;
    int64_t v=k_eval(s,at/ES_SIDE-28,at%ES_SIDE-28,&ok);
    if(!ok)ob_fail("overflow in reflection");
    return v;
}
static int es_equality(const char *a,const char *b){
    for(int i=0;i<ES_POINTS;i++)if(es_value(a,i)!=es_value(b,i))return i;
    return -1;
}
// Every line is a concrete action in the search grammar. If two actions
// collide, the learner can ask whether one can be erased on the full grid.
// A counterexample invalidates the conjecture and can split other pairs.
static int es_reflect(const EsMemory *memory,EProgram *plan,int random_order,int steps,FILE *trace){
    EsLine *all=calloc(ES_TOTAL,sizeof *all);
    EsQuestion *query=calloc(ES_TOTAL,sizeof *query);
    if(!all||!query)ob_fail("out of memory");
    int n=es_catalog(memory,plan,all),q=0;
    int heads[8192]={0},link[ES_TOTAL],probe[KEX];uint32_t seed=20031119u;
    for(int j=0;j<KEX;j++)probe[j]=(int)(es_random(&seed)%ES_POINTS);
    for(int i=0;i<n;i++){
        EsLine *a=all+i;uint32_t h=0;
        for(int k=0;k<KEX;k++){
            a->sample[k]=es_value(a->expr,probe[k]);
            h=h*1000003u+(uint32_t)a->sample[k];
        }
        h=(h*2654435769u)>>19;
        int prev=-1;
        for(int p=heads[h];p;p=link[p-1])
            if(!memcmp(all[p-1].sample,a->sample,sizeof a->sample))prev=p-1;
        link[i]=heads[h];heads[h]=i+1;
        if(a->slot<0||prev<0)continue;
        unsigned rank=random_order?es_random(&seed):(unsigned)i;
        query[q++]=(EsQuestion){i,prev,rank};
    }
    qsort(query,q,sizeof *query,es_earlier);
    int kept=0,rejected=0,checked=0,preempt=0;
    int sparks[32],ns=0;
    if(trace)fprintf(trace,"action,earlier,slot,code,decision,witness_x,witness_y\n");
    for(int j=0;j<q&&checked<steps;j++){
        EsLine *a=all+query[j].a,*b=all+query[j].b;
        if(!random_order){
            // Counterexamples to earlier conjectures become new observations.
            // Reopen the equivalence class, looking for a different witness.
            int prev=-1;
            for(int k=link[query[j].a];k;k=link[k-1]){
                EsLine *other=all+k-1;
                if(memcmp(a->sample,other->sample,sizeof a->sample))continue;
                int r=0;
                for(;r<ns;r++)if(es_value(a->expr,sparks[r])!=es_value(other->expr,sparks[r]))break;
                if(r==ns)prev=k-1;
            }
            if(prev<0){preempt++;continue;}
            b=all+prev;
        }
        int counter=es_equality(a->expr,b->expr);checked++;
        if(!random_order&&counter>=0&&ns<32)sparks[ns++]=counter;
        if(counter<0){
            plan->omit[a->slot]|=(unsigned char)(1u<<a->op);kept++;
        }else rejected++;
        if(trace){
            fprintf(trace,"%s,%s,%d,%d,",a->expr,b->expr,a->slot,a->op);
            if(counter<0)fprintf(trace,"reuse,,\n");
            else fprintf(trace,"reject,%d,%d\n",counter/57-28,counter%57-28);
        }
    }
    free(all);free(query);
    fprintf(stderr,"catalog=%d conjectures=%d tested=%d reuse=%d rejected=%d screened=%d\n",n,q,checked,kept,rejected,preempt);
    return kept;
}
