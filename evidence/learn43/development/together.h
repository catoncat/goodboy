// Track the redundant operations of a search. One per-query audit log,
// explicitly reset before each task. Never read past logs at inference.
enum { NSLOT=4096,NCUT=2050,WS=10 };
typedef struct { char src[WS],dst[WS]; unsigned short hits; signed char proof; } Rel;
typedef struct { int n; unsigned char visits[42]; unsigned short tab[NSLOT];Rel r[NCUT]; } Memory;
typedef struct {
    const Memory *db;
    unsigned short seen[NSLOT],n;
    int skipped,collisions;
    Rel log[NCUT];
} Trace;
static unsigned slot(const char *s){
    unsigned h=0;for(;*s;s++)h=h*131+(unsigned char)*s;
    return (h*2654435769u)>>(32-12);
}
static int indexof(const Memory *m,const char *s){
    unsigned h=slot(s);
    while(m->tab[h]&&strcmp(s,m->r[m->tab[h]-1].src))h=(h+1)&4095;
    return h;
}
static int prove(const char *a,const char *b){
    for(int x=-28;x<=28;x++)for(int y=-28;y<=28;y++){
        int ok=1;int64_t u=k_eval(a,x,y,&ok),v=k_eval(b,x,y,&ok);
        if(!ok||u!=v)return 0;
    }
    return 1;
}
static int certify(Memory *m,int limit) {
    int checked=0;
    for(int i=0;i<m->n&&checked<limit;i++){
        Rel *r=m->r+i;
        if(!r->proof&&r->hits>=2){r->proof=prove(r->src,r->dst)?1:-1;checked++;}
    }
    return checked;
}
static void digest_trace(Memory *m,const Trace *t) {
    for(int j=0;j<t->n;j++){
        const Rel *v=t->log+j;
        unsigned p=indexof(m,v->src);
        if(!m->tab[p]&&m->n<NCUT){
            m->r[m->n]=*v;m->tab[p]=++m->n;
        }else if(m->tab[p]){
            Rel *r=m->r+(m->tab[p]-1);
            if(r->proof)continue;
            if(!strcmp(r->dst,v->dst)){
                if(r->hits<60000)r->hits++;
            }else if(r->hits>1)r->hits--;
            else *r=*v;
        }
    }
#ifndef QUOTA
#define QUOTA 18
#endif
    certify(m,QUOTA);
}
static void trace_try(Trace *t,KSearch *e,const char *body,int l,int r,int keep){
    if(k_stop(e))return;
    if(!keep){k_try(e,body,l,r,0);return;}
    KTerm *a=e->terms+l,*b=e->terms+r,v;
    if(!k_join(v.expr,body,a->expr,b->expr)){e->tries++;return;}
    int brief=strlen(v.expr)<WS;
    if(brief&&t->db->n){
        int n=t->db->tab[indexof(t->db,v.expr)];
        if(n){
            const Rel *p=&t->db->r[n-1];
            if(p->proof==1){
                int has=t->seen[slot(p->dst)];
                if(has&&!strcmp(e->terms[has-1].expr,p->dst)){t->skipped++;return;}
            }
        }
    }
    int ok=1;e->tries++;
    for(int j=0;j<KEX;j++){
        v.v[j]=k_eval(body,a->v[j],b->v[j],&ok);
        if(!ok)return;
    }
    if(!memcmp(v.v,e->goal.v,sizeof v.v)){e->done=1;e->solution=v;return;}
    int hit=k_find(e,&v);
    if(hit>=0){
        const char *other=e->terms[hit].expr;
        if(brief && strlen(other)<WS && strcmp(other,v.expr)&&t->n<NCUT){
            Rel *rec=t->log+t->n++;
            strcpy(rec->src,v.expr);strcpy(rec->dst,other);rec->hits=1;rec->proof=0;
        }
        return;
    }
    e->terms[e->n]=v;e->slots[-1-hit]=++e->n;
    if(brief)t->seen[slot(v.expr)]=e->n;
}
static int event_kind(const char *s){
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
static void credit_events(Memory*m,const char*s,int pass,const int64_t*x,const int64_t*y,const int64_t*z){
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(int i=0;s[i];i++)if(k_arity(s[i]) && k_span(s+i)<=4){
        unsigned char *freq=&m->visits[event_kind(s+i)];
        if(*freq<6)++*freq;
    }
}
typedef struct {int id,priority;} Choice;
static int better(const void*a,const void*b){
    const Choice *u=a,*v=b;
    return u->priority==v->priority?u->id-v->id:v->priority-u->priority;
}
static const char *const ops6[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
static void pair6(Trace *t,KSearch *e,int i,int j){
    for(int k=0;k<6&&!k_stop(e);++k){
        if((i==j&&(k>1)) || ((i==2||j==2)&&k<2) || ((i==3||j==3)&&k==0))continue;
        trace_try(t,e,ops6[k],i,j,1);
    }
}
// Hash a vector modulo global sign. The sign is checked in full on hits.
// Indexing existing rows does not synthesize a negated candidate column.
static unsigned bucket(const int64_t*v){
    uint64_t h=0;int neg=0;
    for(int i=0;i<12;i++)if(v[i]){neg=v[i]<0;break;}
    for(int i=0;i<12;i++){
        uint64_t u=(uint64_t)v[i];
        h=(h^(neg?0-u:u))*UINT64_C(1099511628211);
    }
    return (unsigned)((h^(h>>32))&16383);
}
static void signed_join(KSearch *e,int i,int *map){
    for(int neg=0;neg<2&&!k_stop(e);neg++){
        e->tries++;
        int64_t v[12];
        for(int j=0;j<12;j++){
            int64_t a=e->terms[i].v[j];
            v[j]=e->goal.v[j]+(neg?a:-a);
        }
        for(unsigned h=bucket(v);map[h];h=(h+1)&16383){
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
static void joins(KSearch *e,int end){
    if(k_stop(e))return;
    int map[16384]={0};
    for(int i=0;i<end;i++){
        unsigned h=bucket(e->terms[i].v);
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
            if(u<z)lt|=1<<r;if(u>z)gt|=1<<r;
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
        signed_join(e,i,map);
    }
}
static void ask(Trace *journal,const Memory *m,KSearch *e){
    for(int i=0;i<4;i++){
        KTerm t=e->terms[i];e->tries++;
        int p=k_find(e,&t);if(p<0)e->slots[-1-p]=i+1;e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
    }
    for(int i=0;i<4;i++)journal->seen[slot(e->terms[i].expr)]=i+1;
    for(int i=0;i<2;i++)trace_try(journal,e,"-0x",i,0,1);
    for(int i=0;i<4;i++){
        if(i<2)trace_try(journal,e,"ax",i,0,1);
        for(int j=0;j<=i;j++)pair6(journal,e,i,j);
    }
    int one=e->n;
    joins(e,one);
    for(int i=4;i<one&&!k_stop(e);i++) trace_try(journal,e,"ax",i,0,1);
    int end=e->n;
    Choice c[128];int nc=0;
    for(int i=4;i<end&&!k_stop(e);i++){
        e->tries++;
        int weight=m->visits[event_kind(e->terms[i].expr)];
        const char *s=e->terms[i].expr;
        int prior=-3*(int)strlen(s)-(strchr(s,'0')?5:0);
        if(!strpbrk(s,"01") && i<one)prior+=10;
        int support=weight;
        c[nc++]=(Choice){i,prior+2*support};
    }
    qsort(c,nc,sizeof(*c),better);
    int beam=nc<26?nc:26;
    for(int i=0;i<beam&&!k_stop(e);i++){
        int t=c[i].id;
        for(int j=0;j<4;j++)pair6(journal,e,t,j);
        for(int j=0;j<=i;j++)pair6(journal,e,t,c[j].id);
    }
    int base=e->n;
    for(int i=0;i<one&&!k_stop(e);i++)k_demand(e,i);
    // Widen to the omitted atoms with a single variable before deeper joins.
    for(int i=beam;i<nc&&!k_stop(e);i++)if(c[i].id<one)
        for(int k=0;k<2;k++)pair6(journal,e,c[i].id,k);

    for(int i=end;i<base&&!k_stop(e);i++){
        if(strlen(e->terms[i].expr)>6 || strchr(e->terms[i].expr,'*'))continue;
        trace_try(journal,e,"*xx",i,0,1);
        trace_try(journal,e,"+xx",i,0,1);
    }
    for(int i=end;i<base&&!k_stop(e);i++)trace_try(journal,e,"ax",i,0,1);
    joins(e,e->n);
    for(int i=beam;i<nc&&!k_stop(e);i++){
        int t=c[i].id;
        for(int j=-4;j<=i&&!k_stop(e);j++){
            int prev=e->n;pair6(journal,e,t,j<0?j+4:c[j].id);
            for(int h=prev;h<e->n&&!k_stop(e);h++)k_demand(e,h);
        }
    }
}

static Trace work;
static void query(const Memory *m,KSearch *e){
    memset(&work,0,sizeof work);work.db=m;
    ask(&work,m,e);
}
static void update(Memory *m,const char *s,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
    credit_events(m,s,pass,x,y,z);
    digest_trace(m,&work);
}
