// When separate counters overflow the budget, forget the partition.
// A prefix may contribute to multiple future responses with different weights.
// Each elimination step removes a rank-one slice of a nonzero residual.
enum { WW_EDGES=2048 };
typedef struct { unsigned char from,x,to; uint32_t factor; } WwEdge;
struct WsWeights { int count; WwEdge edges[WW_EDGES]; };
static int ww_add(WsWeights *w,int q,int x,int dest,uint32_t factor) {
    if(!factor)return 1;
    if(w->count==WW_EDGES)return 0;
    w->edges[w->count++]=(WwEdge){(unsigned char)q,(unsigned char)x,
                                    (unsigned char)dest,factor};
    return 1;
}
// Check independently by running one path sum on every complete word.
// Edges were emitted in depth order. No update here consumes current-layer output.
static int ww_check(WsPlan *m,const WsTeacher *t,const WsWeights *w) {
    int size=m->pow[m->k];
    if((unsigned)(w->count*size)>gd_verify_left)return 0;
    gd_verify_left-=(unsigned)(w->count*size);
    for(int word=0;word<size;word++) {
        uint32_t val[WS_Q]={1},answer=0;
        for(int i=0;i<w->count;i++) {
            WwEdge e=w->edges[i];
            if(word/m->pow[m->k-1-m->depth[e.from]]%m->a!=e.x)continue;
            uint32_t delta=val[e.from]*e.factor;
            if(e.to)val[e.to]+=delta;
            else answer+=delta;
        }
        if(answer!=t->y[word])return 0;
    }
    return 1;
}
static int ww_fit(WsPlan *m,const WsTeacher *t,const WsPlan *prior) {
    if(gd_mode!=GD_AUTO)return 0;
    if(hexplain)fputs(prior?"  compare weighted continuations\n":
        "  refute distinct-state representation: capacity reached; try weighted continuations\n",stderr);
    WsWeights w={0};
    uint32_t a[WS_WORDS],basis[WS_WORDS];
    int start=0,rows=1,cols=m->pow[m->k];
    memcpy(a,t->y,(size_t)cols*sizeof *a);
    m->n=1;
    for(int d=1;d<m->k;d++) {
        rows*=m->a;cols/=m->a;
        int rank=0,next=m->n;
        for(;;) {
            // A pivot with the smallest power of two divides every entry
            // over Z/(2^32). Only the odd part is inverted.
            int pivot=-1;
            uint32_t power=0;
            for(int i=0;i<rows*cols;i++)if(a[i]) {
                uint32_t low=a[i] & (0u-a[i]);
                if(!power || low<power) { power=low;pivot=i; }
            }
            if(pivot<0)break;
            if(m->n==WS_Q)return 0;
            uint32_t odd=a[pivot]/power,inv=1u;
            for(int step=0;step<5;step++)inv*=2u-odd*inv;
            int index=m->n++;
            m->depth[index]=d;
            uint32_t *b=basis+rank*cols;
            memcpy(b,a+(pivot/cols)*cols,(size_t)cols*sizeof *a);
            for(int r=0;r<rows;r++) {
                uint32_t *line=a+r*cols;
                uint32_t factor=(line[pivot%cols]/power*inv)&(UINT32_MAX/power);
                if(!factor)continue;
                if(!ww_add(&w,start+r/m->a,r%m->a,index,factor))return 0;
                for(int j=0;j<cols;j++)line[j]-=factor*b[j];
            }
            ++rank;
        }
        if(hexplain)fprintf(stderr,"  revise weighted depth=%d: %d rows -> %d coordinates\n",d,rows,rank);
        start=next;rows=rank;
        memcpy(a,basis,(size_t)(rows*cols)*sizeof *a);
    }
    for(int i=0;i<rows*m->a;i++)
        if(!ww_add(&w,start+i/m->a,i%m->a,0,a[i]))return 0;
    if(prior) {
        int edges=0;
        for(int q=0;q<prior->n;q++)for(int x=0;x<m->a;x++)
            edges+=prior->depth[q]==m->k-1?prior->cost[q][x]!=0:prior->to[q][x]>=0;
        if(m->n>=prior->n || w.count>edges) {
            if(hexplain)fputs("  keep distinct counters: no joint reduction\n",stderr);
            return 0;
        }
    }
    if(!ww_check(m,t,&w))return 0;
    if(hexplain)fprintf(stderr,"  verified %d/%d tuples, %d weighted states, %d edges\n",
        m->pow[m->k],m->pow[m->k],m->n-1,w.count);
    m->weighted=take(sizeof w);
    *m->weighted=w;
    return 1;
}
static int ww_rebuild(WsPlan *m,const WsTeacher *t) {
    return ww_fit(m,t,NULL);
}
static void ww_compare(WsPlan *m,const WsTeacher *t) {
    if(gd_mode!=GD_AUTO || m->n<=m->k)return;
    WsPlan candidate=*m;
    if(ww_fit(&candidate,t,m))*m=candidate;
}
#include "edge_loop.h"
static void ww_change(int id,const WsPlan *m,int undo) {
    if(ww_packed(m)) { ww_loop(id,m,undo);return; }
    const WsWeights *w=m->weighted;
    gen("switch(hx %% %du){\n",m->a);
    for(int x=0;x<m->a;x++) {
        gen("case %d:\n",x);
        for(int j=0;j<w->count;j++) {
            WwEdge e=w->edges[undo?j:w->count-1-j];
            if(e.x!=x)continue;
            const char *dst=e.to?fmtstr("wc%d_%d",id,e.to):fmtstr("v%d",id);
            const char *src=e.from?fmtstr("wc%d_%d",id,e.from):"1u";
            gen("%s%s%s*%uu;\n",dst,undo?"-=":"+=",src,e.factor);
        }
        gen("break;\n");
    }
    gen("}\n");
}
