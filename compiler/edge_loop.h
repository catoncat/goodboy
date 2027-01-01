// Emit a sparse per-symbol program for a large transition graph. The
// ordering encodes the update direction. Slot 0 mirrors the observation.
// The final slot holds the unit weight for the empty prefix.
static int ww_packed(const WsPlan *m) {
    return m->weighted && m->weighted->count>128;
}
static void ww_loop(int id,const WsPlan *m,int undo) {
    const WsWeights *w=m->weighted;
    int used=0;
    gen("{static const U at_e[]={0u");
    for(int x=0;x<m->a;x++) {
        for(int j=0;j<w->count;j++)used+=w->edges[j].x==x;
        gen(",%du",used);
    }
    gen("};\nstatic const struct {U scale;unsigned char src,dst;} steps[]={\n");
    for(int x=0;x<m->a;x++)for(int j=0;j<w->count;j++) {
        WwEdge e=w->edges[undo?j:w->count-1-j];
        if(e.x==x)gen("{%uu,%d,%d},\n",e.factor,e.from?e.from:m->n,e.to);
    }
    gen("};\nU symbol=hx%%%du;for(U j=at_e[symbol];j<at_e[symbol+1];j++){\n",m->a);
    gen("wr%d[steps[j].dst]%swr%d[steps[j].src]*steps[j].scale;}\n",id,undo?"-=":"+=",id);
    gen("v%d=wr%d[0];}\n",id,id);
}
