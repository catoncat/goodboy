/* Learn a layered transducer from the batch cost of a single ordered tuple.
   State 0 is the empty tuple. -1 is the implicit zero continuation. */
enum { WS_A=16, WS_Q=64, WS_WORDS=4096 };
typedef struct WsWeights WsWeights;
typedef struct {
    WsWeights *weighted;
    int k,a,n,pow[5],depth[WS_Q],rep[WS_Q],to[WS_Q][WS_A];
    uint32_t cost[WS_Q][WS_A];
} WsPlan;
static WsPlan *ws_cache[GB_DECLS+1];
static unsigned char ws_kernel[GB_DECLS+1];
static GdProg *ws_program[GB_DECLS+1];
typedef struct {
    uint32_t y[WS_WORDS];
    int nt[4],test[4][WS_Q];
} WsTeacher;
#include "weighted.h"

/* Recognize ordinary loops. The only calls are builtin len and a pure
   scalar kernel. Every argument is reduced before the call, in time order. */
static Decl *ws_read(Decl *f,WsPlan *m) {
    HLoopReader r={.next=f->body,.array=f->fields[0].name.s};
    if(find_decl("len") || find_decl(r.array) || equal(r.array,"len"))return NULL;
#define WS_NEED(t) do { if(!hloop_take(&r,(t)))return NULL; } while(0)
    WS_NEED("{"); WS_NEED("var");
    r.acc=hloop_binding(&r);
    if(!r.acc)return NULL;
    WS_NEED("="); WS_NEED("0u"); WS_NEED(";");
    while(hloop_take(&r,"each")) {
        if(r.depth==4)return NULL;
        const char *idx=hloop_binding(&r);
        if(!idx)return NULL;
        WS_NEED("in");
        if(r.depth) { WS_NEED(r.index[r.depth-1]); }
        else { WS_NEED("len"); WS_NEED("("); WS_NEED(r.array); WS_NEED(")"); }
        WS_NEED("{");
        r.index[r.depth++]=idx;
    }
    m->k=r.depth;
    if(m->k<2)return NULL;
    WS_NEED(r.acc); WS_NEED("="); WS_NEED(r.acc); WS_NEED("+");
    Decl *g=find_decl(r.next->s);
    if(!g || g->kind!=D_FN || g->nargs!=m->k)return NULL;
    if(g->type!=TY_U32)return NULL;
    for(int i=0;i<g->nargs;i++)if(g->fields[i].type!=TY_U32)return NULL;
    ++r.next; WS_NEED("(");
    for(int i=m->k;i-->0;) {
        WS_NEED(r.array); WS_NEED("["); WS_NEED(r.index[i]); WS_NEED("]"); WS_NEED("%");
        Word w=*r.next;
        if(!isdigit((unsigned char)*w.s))return NULL;
        uint32_t a=0;
        const char *digits=w.s;
        while(*digits>='0' && *digits<='9') {
            a=10u*a+(uint32_t)(*digits++-'0');
            if(a>WS_A)return NULL;
        }
        if(!equal(digits,"u"))return NULL;
        if(!a || a>WS_A || (m->a && (int)a!=m->a))return NULL;
        m->a=(int)a; ++r.next;
        if(i) { WS_NEED(","); }
    }
    WS_NEED(")"); WS_NEED(";");
    for(int i=0;i<m->k;i++) { WS_NEED("}"); }
    WS_NEED("return"); WS_NEED(r.acc); WS_NEED(";"); WS_NEED("}");
#undef WS_NEED
    return g;
}

// Type-check any referenced scalar kernels before their consumers,
// independent of source order. Only a watch can request this restriction.
static void ws_collect(void) {
    for(int i=0;i<nmodule;i++) {
        Module *m=modules+i;
        for(int j=0;j+3<m->count;j++) {
            Word *w=m->data+j;
            if(!equal(w->s,"watch") || !word_id(w[1].s) || !equal(w[2].s,"="))continue;
            Decl *f=find_decl(w[3].s);
            if(!hsignature(f))continue;
            WsPlan tmp={0};
            Decl *g=ws_read(f,&tmp);
            if(g)ws_kernel[g->id]=1;
        }
    }
}
static void ws_save(Decl *g) {
    if(ds_prog.limit)problem(g->name,"a watch tuple cost must return a pure u32 expression");
    size_t bytes=offsetof(GdProg,code)+sizeof(DsInst)*ds_prog.n;
    GdProg *p=take(sizeof *p);
    memcpy(p,&ds_prog,bytes);
    ws_program[g->id]=p;
}

/* Proposer sees only outcomes of distinguishing suffixes at this depth.
   Each representative is a base-a prefix. Never memoize entire histories. */
static int ws_class(WsPlan *m,const WsTeacher *t,int d,int prefix) {
    int stride=m->pow[m->k-d];
    for(int q=-1;q<m->n;q++) {
        if(q>=0 && m->depth[q]!=d)continue;
        int i=0;
        for(;i<t->nt[d];i++) {
            int tail=t->test[d][i];
            uint32_t ref=q<0?0:t->y[m->rep[q]*stride+tail];
            if(t->y[prefix*stride+tail]!=ref)break;
        }
        if(i==t->nt[d])return q;
    }
    if(m->n==WS_Q)return -2;
    m->rep[m->n]=prefix; m->depth[m->n]=d;
    return m->n++;
}
static void ws_word(const WsPlan *m,int word,int len) {
    fputc('[',stderr);
    for(int i=len;i-->0;)fprintf(stderr,"%s%d",i==len-1?"":",",word/m->pow[i]%m->a);
    fputc(']',stderr);
}
static int ws_learn(WsPlan *m,Decl *g) {
    GdProg *p=ws_program[g->id];
    if(!p)problem(g->name,"unresolved watch kernel");
    if(hmode!=H_DISCOVER || gd_mode==GD_SOURCE)return 0;
    m->pow[0]=1;
    for(int d=1;d<=m->k;d++)m->pow[d]=m->pow[d-1]*m->a;
    int size=m->pow[m->k];
    if(size>WS_WORDS || (uint64_t)size*p->n>128000000u-gd_work)return 0;
    gd_work+=(unsigned)size*p->n;
    WsTeacher t={0};
    for(int w=0;w<size;w++) {
        uint32_t x[4]={0};
        for(int i=0;i<m->k;i++)x[i]=w/m->pow[m->k-i-1]%m->a;
        if(!gd_value(p,x,0,&t.y[w])) {
            if(hexplain) { fputs("  possible trap ",stderr);ws_word(m,w,m->k);fputc('\n',stderr); }
            return 0;
        }
    }
    for(int round=0;round<=WS_Q;round++) {
        m->n=1;
        for(int q=0;q<m->n;q++)for(int x=0;x<m->a;x++) {
            int prefix=m->rep[q]*m->a+x, d=m->depth[q]+1;
            if(d==m->k)m->cost[q][x]=t.y[prefix];
            else if((m->to[q][x]=ws_class(m,&t,d,prefix))==-2)return ww_rebuild(m,&t);
        }
        if(hexplain)fprintf(stderr,"  %s %d: %d hidden counters\n",round?"revise":"guess",round,m->n-1);
        int w;
        for(w=0;w<size;w++) {
            int q=0;
            for(int i=m->k-1;i>0 && q>=0;i--)q=m->to[q][w/m->pow[i]%m->a];
            uint32_t got=q<0?0:m->cost[q][w%m->a];
            if(got==t.y[w])continue;
            if(hexplain) {
                fputs("  refute ",stderr);ws_word(m,w,m->k);
                fprintf(stderr," predicted=%u actual=%u",got,t.y[w]);
            }
            /* Replace prefixes by their representatives, one edge at a
               time. The first change in cost is a false merge. */
            q=0;
            int d=1;
            for(;d<m->k;d++) {
                int stride=m->pow[m->k-d], tail=w%stride;
                q=m->to[q][w/stride%m->a];
                uint32_t hybrid=q<0?0:t.y[m->rep[q]*stride+tail];
                if(hybrid!=t.y[w]) {
                    if(hexplain) {
                        fprintf(stderr," split depth=%d suffix=",d);
                        ws_word(m,tail,m->k-d); fputc('\n',stderr);
                    }
                    if(gd_mode==GD_ONCE)return 0;
                    if(t.nt[d]==WS_Q)return ww_rebuild(m,&t);
                    t.test[d][t.nt[d]++]=tail;
                    break;
                }
                if(q<0)return 0;
            }
            if(d==m->k)return 0;
            break;
        }
        if(w==size) {
            if(hexplain) {
                fprintf(stderr,"  verified %d/%d tuples, %d revisions, all lengths by subsequence expansion\n",size,size,round);
                for(int i=1;i<m->n;i++) {
                    fprintf(stderr,"  counter %d: count prefixes represented by ",i);
                    ws_word(m,m->rep[i],m->depth[i]);
                    fputc('\n',stderr);
                }
            }
            ww_compare(m,&t);
            return 1;
        }
    }
    return ww_rebuild(m,&t);
}
static int ws_open(HWatch *p) {
    Decl *f=p->fn;
    WsPlan *m=ws_cache[f->id];
    if(!m) {
        m=take(sizeof *m);
        Decl *g=ws_read(f,m);
        if(!g)return 0;
        if(hexplain)fprintf(stderr,"residual %s via %s, alphabet=%d arity=%d\n",f->name.s,g->name.s,m->a,m->k);
        if(!ws_learn(m,g))m->n=0;
        ws_cache[f->id]=m;
    }
    p->record=p->logevent=!m->n || p->undo;
    if(!m->n) {
        if(hexplain && !resolved)fputs("  source: batch replay\n",stderr);
        gen("U v%d=gb_fn%d((GbArray){NULL,0});\n",p->id,f->id);
    } else {
        gen("U v%d=0;\n",p->id);
        if(ww_packed(m))gen("U wr%d[%d]={0};wr%d[%d]=1u;\n",p->id,m->n+1,p->id,m->n);
        else for(int q=1;q<m->n;q++)gen("U wc%d_%d=0;\n",p->id,q);
    }
    return 1;
}
static void ws_change(HWatch *p,WsPlan *m,int undo) {
    int a=p->id;
    if(m->weighted) {ww_change(a,m,undo);return;}
    if(!m->n) {
        gen("v%d=gb_fn%d((GbArray){ht%d->data,hn%d});\n",a,p->fn->id,a,a);
        return;
    }
    /* Breadth-first numbering. Reverse for append so each edge sees the
       old counts; forward for inverse so each predecessor is restored. */
    gen("switch(hx %% %du){\n",m->a);
    for(int x=0;x<m->a;x++) {
        gen("case %d:\n",x);
        for(int j=0;j<m->n;j++) {
            int q=undo?j:m->n-1-j;
            const char *from=q?fmtstr("wc%d_%d",a,q):"1u";
            const char *op=undo?"-=":"+=";
            if(m->depth[q]==m->k-1) {
                if(m->cost[q][x])gen("v%d%s%s*%uu;\n",a,op,from,m->cost[q][x]);
            } else if(m->to[q][x]>=0)gen("wc%d_%d%s%s;\n",a,m->to[q][x],op,from);
        }
        gen("break;\n");
    }
    gen("}\n");
}
