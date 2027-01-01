// Search from the frozen F2 experiment. Public adapter checks the bounded
// integer domain before calling this engine. See evidence/learn43/choice.md.
// No expressions, constants, vectors or cases are persisted. Only counts
// of local branching events in proofs confirmed by the external judge.
typedef struct { unsigned char visits[42]; } EsMemory;
static int es_event_kind(const char *s){
    const char *ops="a+-*mn";int op=(int)(strchr(ops,*s)-ops);
    int n=k_span(s),x=0,y=0,c=0;
    for(int j=1;j<n;j++){
        x+=s[j]=='x';y+=s[j]=='y';c+=s[j]=='0'||s[j]=='1';
    }
    int cls=(!x&&!y)?0:c?((x&&y)?1:2):(x&&y)?3:4;
    if(c==1 && (s[1]=='0'||s[n-1]=='0'))cls=5;
    if(*s=='a'&&n>2)return 36+(x&&y?0:c?1:2)+(s[1]=='m'||s[1]=='n'?3:0);
    return 6*op+cls;
}
static void es_update(EsMemory*m,const char*s,int pass,const int64_t*x,const int64_t*y,const int64_t*z){
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(int i=0;s[i];i++)if(k_arity(s[i]) && k_span(s+i)<=4){
        unsigned char *freq=&m->visits[es_event_kind(s+i)];
        if(*freq<6)++*freq;
    }
}
typedef struct {int id,priority;} EsChoice;
static int es_better(const void*a,const void*b){
    const EsChoice *u=a,*v=b;
    return u->priority==v->priority?u->id-v->id:v->priority-u->priority;
}
static const char *const es_ops6[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
enum { ES_BRANCH=26, ES_PAIRS=ES_BRANCH*4+ES_BRANCH*(ES_BRANCH+1)/2 };
typedef struct {
    int slot,code;
    char before[12],after[12];
} EsCollision;
typedef struct {
    int count;
    EsCollision row[ES_PAIRS*6];
} EsLog;
static void es_pair6(KSearch *e,int i,int j,unsigned omit,EsLog *log,int slot){
    for(int k=0;k<6&&!k_stop(e);++k){
        if((omit&(1u<<k)) || (i==j&&(k>1)) || ((i==2||j==2)&&k<2) || ((i==3||j==3)&&k==0))continue;
        e->tries++;
        KTerm t,*a=e->terms+i,*b=e->terms+j;
        if(!k_join(t.expr,es_ops6[k],a->expr,b->expr))continue;
        // Both operands here are at most an absolute value of one primitive.
        for(int r=0;r<12;r++){
            int64_t x=a->v[r],y=b->v[r];
            t.v[r]=k==0?x*y:k==1?x+y:k==2?x-y:k==3?y-x:
                     k==4?(x>y?x:y):(x<y?x:y);
        }
        if(log&&log->count<ES_PAIRS*6){
            int prev=k_find(e,&t);
            if(prev>=0&&strlen(t.expr)<12&&strlen(e->terms[prev].expr)<12){
                EsCollision *event=&log->row[log->count++];
                event->slot=slot;event->code=k;
                strcpy(event->before,t.expr);strcpy(event->after,e->terms[prev].expr);
            }
        }
        k_insert(e,&t,1);
    }
}
// Hash a vector modulo global sign. The sign is checked in full on hits.
// Indexing existing rows does not synthesize a negated candidate column.
static unsigned es_bucket(const int64_t*v){
    uint64_t h=0;int neg=0;
    for(int i=0;i<12;i++)if(v[i]){neg=v[i]<0;break;}
    for(int i=0;i<12;i++){
        uint64_t u=(uint64_t)v[i];
        h=(h^(neg?0-u:u))*UINT64_C(1099511628211);
    }
    return (unsigned)((h^(h>>32))&16383);
}
static void es_signed_join(KSearch *e,int i,int *map){
    for(int neg=0;neg<2&&!k_stop(e);neg++){
        e->tries++;
        int64_t v[12];
        for(int j=0;j<12;j++){
            int64_t a=e->terms[i].v[j];
            v[j]=e->goal.v[j]+(neg?a:-a);
        }
        for(unsigned h=es_bucket(v);map[h];h=(h+1)&16383){
            int b=map[h]-1;
            const int64_t*u=e->terms[b].v;
            int same=1,opp=1;
            for(int j=0;j<12&&(same||opp);j++){
                same&=u[j]==v[j];opp&=u[j]==-v[j];
            }
            if(same||opp){
                k_try(e,neg?(same?"-yx":"-0+xy"):(same?"+xy":"-xy"),i,b,0);
                break;
            }
        }
    }
}
// Score each operand once. For min/max, a bit indexes a feasible partner.
// Intersect the bitsets for every row not already explained by this operand.
static void es_joins(KSearch *e,int end){
    if(k_stop(e))return;
    int map[16384]={0};
    for(int i=0;i<end;i++){
        unsigned h=es_bucket(e->terms[i].v);
        while(map[h])h=(h+1)&16383;
        map[h]=i+1;
    }
    int idx[2][64],cnt[2]={0},fac[64],nf=0;
    uint64_t conflicts[2][12]={{0}},present[2]={0};
    for(int i=0;i<end&&!k_stop(e);i++){
        e->tries++;
        int lt=0,gt=0,div=1,zero=0;
        KTerm want;
        for(int r=0;r<12;r++){
            int64_t u=e->terms[i].v[r],z=e->goal.v[r];
            if(u<z)lt|=1<<r;
            if(u>z)gt|=1<<r;
            if(!u){if(z)div=0;zero=1;}
            else if((z==INT64_MIN&&u==-1)||z%u)div=0;else want.v[r]=z/u;
        }
        if(div&&!zero&&!k_stop(e)){
            e->tries++;int p=k_find(e,&want);if(p>=0)k_try(e,"*xy",i,p,0);
        }
        if(div && i!=2 && i!=3 && nf<40){
            if(zero)for(int j=0;j<nf&&!k_stop(e);j++)k_try(e,"*xy",i,fac[j],0);
            fac[nf++]=i;
        }
        for(int k=0;k<2&&!k_stop(e);k++){
            if((k?lt:gt)||(lt|gt)==4095)continue;
            int mask=lt|gt;
            e->tries++;
            uint64_t avail=present[k];
            for(int j=mask;j;j&=j-1)avail &= ~conflicts[k][__builtin_ctz(j)];
            if(avail)k_try(e,k?"nxy":"mxy",i,idx[k][__builtin_ctzll(avail)],0);
            if(cnt[k]<64){
                uint64_t bit=UINT64_C(1)<<cnt[k];present[k]|=bit;
                for(int j=mask;j;j&=j-1)conflicts[k][__builtin_ctz(j)]|=bit;
                idx[k][cnt[k]++]=i;
            }
        }
        es_signed_join(e,i,map);
    }
}
static int es_stem(const EsMemory *m,KSearch *e,EsChoice *c,int *first){
    for(int i=0;i<4;i++){
        KTerm t=e->terms[i];e->tries++;
        int p=k_find(e,&t);if(p<0)e->slots[-1-p]=i+1;e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return 0;}
    }
    for(int i=0;i<2;i++)k_try(e,"-0x",i,0,1);
    for(int i=0;i<4;i++){
        if(i<2)k_try(e,"ax",i,0,1);
        for(int j=0;j<=i;j++)es_pair6(e,i,j,0,NULL,0);
    }
    int one=e->n;
    es_joins(e,one);
    for(int i=4;i<one&&!k_stop(e);i++) k_try(e,"ax",i,0,1);
    int end=e->n;
    int nc=0;
    for(int i=4;i<end&&!k_stop(e);i++){
        e->tries++;
        int weight=m->visits[es_event_kind(e->terms[i].expr)];
        const char *s=e->terms[i].expr;
        int prior=-3*(int)strlen(s)-(strchr(s,'0')?5:0);
        if(!strpbrk(s,"01") && i<one)prior+=10;
        int support=weight;
        c[nc++]=(EsChoice){i,prior+2*support};
    }
    qsort(c,nc,sizeof(*c),es_better);
    *first=one;
    return nc;
}
typedef struct {
    EsMemory stats;
    int first,end;
    char words[128][8];
    unsigned char omit[ES_PAIRS];
} EProgram;
static int es_same_stem(const EProgram *plan,const KSearch *e,const EsMemory *m,int one) {
    if(!plan||plan->first!=one||plan->end!=e->n||memcmp(&plan->stats,m,sizeof *m))return 0;
    for(int i=0;i<e->n;i++)if(strcmp(plan->words[i],e->terms[i].expr))return 0;
    return 1;
}
static void es_query(const EsMemory *m,KSearch *e,const EProgram *plan,EsLog *log){
    int one=0;EsChoice c[128];
    int nc=es_stem(m,e,c,&one);
    if(k_stop(e))return;
    int end=e->n,at=0;
    int beam=nc<ES_BRANCH?nc:ES_BRANCH;
    const unsigned char *skip=es_same_stem(plan,e,m,one)?plan->omit:NULL;
    if(!skip)log=NULL;
    for(int i=0;i<beam&&!k_stop(e);i++){
        int t=c[i].id;
        for(int j=0;j<4;j++,at++)es_pair6(e,t,j,skip?skip[at]:0,log,at);
        for(int j=0;j<=i;j++,at++)es_pair6(e,t,c[j].id,skip?skip[at]:0,log,at);
    }
    int base=e->n;
    for(int i=0;i<one&&!k_stop(e);i++)k_demand(e,i);
    // Widen to omitted atoms with a single variable before deeper joins.
    for(int i=beam;i<nc&&!k_stop(e);i++)if(c[i].id<one)
        for(int k=0;k<2;k++)es_pair6(e,c[i].id,k,0,NULL,0);

    for(int i=end;i<base&&!k_stop(e);i++){
        if(strlen(e->terms[i].expr)>6 || strchr(e->terms[i].expr,'*'))continue;
        k_try(e,"*xx",i,0,1);
        k_try(e,"+xx",i,0,1);
    }
    for(int i=end;i<base&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
    es_joins(e,e->n);
    for(int i=beam;i<nc&&!k_stop(e);i++){
        int t=c[i].id;
        for(int j=-4;j<=i&&!k_stop(e);j++){
            int prev=e->n;es_pair6(e,t,j<0?j+4:c[j].id,0,NULL,0);
            for(int h=prev;h<e->n&&!k_stop(e);h++)k_demand(e,h);
        }
    }
}
