// A slot is a reduction of a term in the new event x and OLD child slots.
// Slots are numbered in dependency order. A projection may mention as-yet
// unknown outer events, but its state updates cannot depend on the future.
typedef struct { int op; HExpr *term; } HSlot;
// A response is a function of the next event, represented by its pure
// reduction and the shared input log. It is never a scalar snapshot.
typedef struct { HExpr *source; int used,inverse; } HResponse;
typedef struct {
    HExpr *source,*projection;
    int available;
} HProof;
typedef struct HWatch {
    int id,undo,editable,n,proofs,hidden,record,logevent,responses;
    HSlot slot[H_SLOTS];
    HResponse response[H_SLOTS];
    HProof proof[H_SLOTS];
    HExpr *read;
    Decl *fn;
} HWatch;
typedef struct { HExpr *past,*future; } HPart;
typedef struct { HPart parts[H_PARTS];int n; } HSplit;
#include "history_proof.h"

static HExpr *hmake(int k,HExpr *a,HExpr *b) {
    if (k==H_MUL) {
        if(a==hconst(1))return b;
        if(b==hconst(1))return a;
        if(a==hconst(0) || b==hconst(0))return hconst(0);
    }
    if(k==H_ADD && a==hconst(0))return b;
    if((k==H_ADD || k==H_SUB) && b==hconst(0))return a;
    return hbin(k,a,b);
}
// Return 1 for a current item or old slot, 2 for an outer item.
static int hdeps(HExpr *e,uint32_t depth) {
    if(!e || e->op==H_CONST)return 0;
    if(e->op==H_STATE)return 1;
    if(e->op==H_VAR)return e->id==depth ? 1:2;
    return hdeps(e->left,depth)|hdeps(e->right,depth);
}
static HExpr *hrename(HExpr *e,uint32_t from,uint32_t to) {
    if(!e || !e->left)return e && e->op==H_VAR && e->id==from ? hnew(H_VAR,to,NULL,NULL):e;
    HExpr *a=hrename(e->left,from,to);
    HExpr *b=hrename(e->right,from,to);
    return hnew(e->op,e->id,a,b);
}
static int hreversible(int op) {return op==H_SUM || op==H_PARITY;}
// The inner reduction may inspect only its item and the argument at the
// immediately surrounding level. In particular it may not read an old slot,
// which would need a different snapshot for every visited prefix.
static int hlocal_body(HExpr *e,uint32_t depth) {
    if(e->op==H_CONST)return 1;
    if(e->op==H_VAR)return e->id==depth || e->id==depth-1;
    return e->op>=H_ADD && e->op<=H_XOR &&
        hlocal_body(e->left,depth) && hlocal_body(e->right,depth);
}
static HExpr *hresponse(HWatch *p,HExpr *src) {
    if(src->id<2 || !hlocal_body(src->left,src->id))
        problem(*at,"cannot prove '%s' over a nonlocal future-dependent body",hnames[src->op]);
    int i=0;
    while(i<p->responses && p->response[i].source!=src)++i;
    if(i==p->responses) {
        if(i==H_SLOTS)problem(*at,"history response budget exceeded");
        p->response[p->responses++]=(HResponse){.source=src};
    }
    return hnew(H_RESPONSE,(uint32_t)i,hnew(H_VAR,src->id-1,NULL,NULL),NULL);
}
static void hpart(HSplit *s,HExpr *p,HExpr *q) {
    if(p==hconst(0) || q==hconst(0))return;
    for(int i=0;i<s->n;i++) {
        HPart *t=&s->parts[i];
        if(t->past==p) {t->future=hmake(H_ADD,t->future,q);return;}
        if(t->future==q) {t->past=hmake(H_ADD,t->past,p);return;}
    }
    if(s->n==H_PARTS)problem(*at,"history separation term limit");
    s->parts[s->n++]=(HPart){p,q};
}
// Distribute only where a future and a past variable actually meet.
static void hsplit(HExpr *e,uint32_t depth,HSplit *out) {
    int dep=hdeps(e,depth);
    if(!(dep&2)) {hpart(out,e,hconst(1));return;}
    if(!(dep&1)) {hpart(out,hconst(1),e);return;}
    if(e->op!=H_ADD && e->op!=H_SUB && e->op!=H_MUL)
        problem(*at,"cannot prove a finite separation across '%s'",hnames[e->op]);
    HSplit a={0},b={0};
    hsplit(e->left,depth,&a);hsplit(e->right,depth,&b);
    if(e->op==H_MUL) {
        for(int i=0;i<a.n;i++)for(int j=0;j<b.n;j++)
            hpart(out,hmake(H_MUL,a.parts[i].past,b.parts[j].past),
                hmake(H_MUL,a.parts[i].future,b.parts[j].future));
    } else {
        for(int i=0;i<a.n;i++)hpart(out,a.parts[i].past,a.parts[i].future);
        for(int i=0;i<b.n;i++)hpart(out,b.parts[i].past,e->op==H_SUB ?
            hmake(H_SUB,hconst(0),b.parts[i].future):b.parts[i].future);
    }
}
static HExpr *hslot(HWatch *p,int op,HExpr *body,uint32_t d) {
    HExpr *term=hrename(body,d,0);
    int i=0;
    while(i<p->n && !(p->slot[i].op==op && p->slot[i].term==term))++i;
    if(i==p->n) {
        if(i==H_SLOTS)problem(*at,"history state budget exceeded");
        p->slot[p->n++]=(HSlot){op,term};
    }
    return hnew(H_STATE,(uint32_t)i,NULL,NULL);
}
static HExpr *hderive(HWatch *p,HExpr *e) {
    if(!e->left)return e;
    HExpr *a=hderive(p,e->left);
    if(e->right)return hbin(e->op,a,hderive(p,e->right));
    HExpr *view;
    if(!(hdeps(a,e->id)&2))view=hslot(p,e->op,a,e->id);
    else if(hmode==H_SOURCE_ONLY)problem(*at,"source-only: missing history expression for a future-dependent reduction");
    else if(e->op!=H_SUM)view=hresponse(p,e);
    else {
        HSplit s={0};hsplit(a,e->id,&s);
        view=hconst(0);
        for(int j=0;j<s.n;j++) {
            HExpr *m=hslot(p,H_SUM,s.parts[j].past,e->id);
            view=hmake(H_ADD,view,hmake(H_MUL,m,s.parts[j].future));
        }
        p->hidden+=s.n;
    }
    if(p->proofs==H_SLOTS)problem(*at,"history proof count limit");
    p->proof[p->proofs++]=(HProof){e,view,p->n};
    return view;
}
static void hscope(HExpr *e,uint32_t depth,int slots) {
    if(!e)return;
    if((e->op==H_VAR && (e->id==0 || e->id>=depth)) ||
       (e->op==H_STATE && e->id>=(uint32_t)slots))
        problem(*at,"invalid scope in history certificate");
    hscope(e->left,depth,slots);hscope(e->right,depth,slots);
}
static HExpr *hsubst(HWatch *p,HExpr *e,int initial,uint32_t depth) {
    if(e->op==H_RESPONSE) {
        if(e->id>=(uint32_t)p->responses)problem(*at,"unknown history response");
        HExpr *src=p->response[e->id].source;
        if(depth<2 || src->id!=depth || !hlocal_body(src->left,depth) ||
            e->left!=hnew(H_VAR,depth-1,NULL,NULL) || e->right ||
            (src->op!=H_MAXIMUM && src->op!=H_PARITY && src->op!=H_PRODUCT))
            problem(*at,"invalid strict-prefix response");
        // For every fixed argument u, scanning P ++ [v] consists of scanning
        // P at u and then combining exactly one more term body(v,u).
        if(initial)return hconst(src->op==H_PRODUCT);
        int op=src->op==H_PRODUCT?H_MUL:src->op==H_PARITY?H_XOR:H_MAXIMUM;
        return hbin(op,e,src->left);
    }
    if(e->op==H_STATE) {
        HSlot t=p->slot[e->id];
        if(initial)return hconst(t.op==H_PRODUCT);
        int op=t.op==H_SUM?H_ADD:t.op==H_PRODUCT?H_MUL:t.op==H_PARITY?H_XOR:H_MAXIMUM;
        return hbin(op,e,hrename(t.term,0,depth));
    }
    if(!e->left)return e;
    HExpr *a=hsubst(p,e->left,initial,depth);
    return hbin(e->op,a,hsubst(p,e->right,initial,depth));
}
// Reconstruct each obligation from the ORIGINAL batch tree, in postorder.
// The prover knows nothing about how candidate factors were chosen.
static HExpr *hverify(HWatch *p,HExpr *src,int *next) {
    if(!src->left)return src;
    HExpr *a=hverify(p,src->left,next);
    if(src->right)return hbin(src->op,a,hverify(p,src->right,next));
    if(*next>=p->proofs)problem(*at,"missing history certificate");
    HProof h=p->proof[(*next)++];
    HExpr *v=h.projection;
    if(h.source!=src || h.available>p->n)problem(*at,"mismatched history relation");
    if(v->op==H_RESPONSE && (v->id>=(uint32_t)p->responses || p->response[v->id].source!=src))
        problem(*at,"mismatched response definition");
    hscope(v,src->id,h.available);
    HExpr *base=hsubst(p,v,1,src->id);
    int op=src->op==H_SUM?H_ADD:src->op==H_PRODUCT?H_MUL:src->op==H_PARITY?H_XOR:H_MAXIMUM;
    HExpr *nextval=hsubst(p,v,0,src->id);
    if(!hring_equal(base,hconst(src->op==H_PRODUCT)) ||
       !hring_equal(nextval,hbin(op,v,a)))problem(*at,"unproved history update");
    return v;
}
static void hcheck_slot(HWatch *p,HExpr *e,int before) {
    if(!e)return;
    if(e->op==H_RESPONSE) {
        if(e->id>=(uint32_t)p->responses || e->left!=hnew(H_VAR,0,NULL,NULL) || e->right)
            problem(*at,"history response argument must be the current event");
        HResponse *r=p->response+e->id;
        r->used=1;
        if(hreversible(p->slot[before].op))r->inverse=1;
        p->logevent=1;
    }
    if((e->op==H_VAR && e->id) || (e->op==H_STATE && e->id>=(uint32_t)before) ||
       (e->op>=H_SUM && e->op<=H_PARITY))problem(*at,"non-causal history update");
    hcheck_slot(p,e->left,before);hcheck_slot(p,e->right,before);
}
static void hprove(HWatch *p,HExpr *source) {
    for(int i=0;i<p->n;i++)hcheck_slot(p,p->slot[i].term,i);
    int n=0;
    HExpr *value=hverify(p,source,&n);
    if(n!=p->proofs || value!=p->read)problem(*at,"history readout mismatch");
    hscope(value,1,p->n);
}
