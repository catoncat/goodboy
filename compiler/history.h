#include "history_ir.h"
#include "history_plan.h"
#include "history_witness.h"
#include "discovery.h"
#include "residual.h"
static const char *hscalar(HExpr *e,int id,uint32_t scan) {
    if(e->op==H_CONST)return fmtstr("%uu",e->id);
    if(e->op==H_VAR && scan) {
        if(e->id==scan)return "hz";
        if(e->id==scan-1)return "hx";
        problem(*at,"nonlocal event in strict-prefix scan");
    }
    if(e->op==H_VAR)return id?"hx":e->id?fmtstr("item%u",e->id):"x";
    if(e->op==H_STATE)return id?fmtstr("hs%d_%u",id,e->id):fmtstr("m%u",e->id);
    if(e->op==H_RESPONSE)return id?fmtstr("hr%d_%u",id,e->id):
        fmtstr("r%u(%s)",e->id,hscalar(e->left,0,0));
    const char *a=hscalar(e->left,id,scan);
    const char *b=hscalar(e->right,id,scan);
    return fmtstr("(%s %s %s)",a,hnames[e->op],b);
}
static const char *hvalue(HExpr *e,int id) {return hscalar(e,id,0);}
static void hdescribe(Word binding,HWatch *p) {
    fprintf(stderr,"watch %s = %s, %s\n",binding.s,p->fn->name.s,
        hmode==H_BATCH?"batch replay":hmode==H_SOURCE_ONLY?"source aggregates":"discovered");
    if(hmode==H_BATCH) {fprintf(stderr,"  retain all events, invoke the original batch function\n");return;}
    for(int i=0;i<p->responses;i++) {
        HResponse r=p->response[i];
        HExpr *s=r.source;
        fprintf(stderr,"  r%d(item%u) = %s item%u in strict prefix { %s }, empty %u; %s\n",
            i,s->id-1,hnames[s->op],s->id,hvalue(s->left,0),(unsigned)(s->op==H_PRODUCT),
            !r.used?"unused":p->undo && r.inverse?"scan log on append and undo":"scan log on append");
    }
    for(int i=0;i<p->n;i++) {
        HSlot s=p->slot[i];
        fprintf(stderr,"  m%d = %s over the history of %s (using earlier prefix states), empty %u\n",
            i,hnames[s.op],hvalue(s.term,0),(unsigned)(s.op==H_PRODUCT));
    }
    for(int i=0;i<p->proofs;i++) {
        HProof v=p->proof[i];
        fprintf(stderr,"  relation %d at depth %u: %s\n",i,v.source->id,hvalue(v.projection,0));
    }
    fprintf(stderr,"  observe %s; %d slots, %d lifted terms, %d checked relations; undo %s, %d logged u32/event\n",
        hvalue(p->read,0),p->n,p->hidden,p->proofs,p->undo?"enabled":"disabled",p->record);
}
#include "edit.h"
static void history_declare(Word start) {
    if(in_rank)problem(start,"cannot open a watch inside a producer");
    Word id=identifier();expect("=");Word fn=identifier();
    Decl *f=find_decl(fn.s);
    if(!hsignature(f))problem(fn,"watch requires fn ([u32]) -> u32");
    int undo=eat("with"), editable=undo && eat("edits");
    if(undo && !editable)expect("undo");
    expect(";");
    HWatch *p=take(sizeof *p);
    HExpr *source=hsource[f->id-1];
    if(!source)source=history_loops(f);
    p->fn=f;p->undo=undo;
    int a=p->id=++serial;
    if(editable) {
        p->editable=1;
        ed_open(p,source);
    } else if(!source) {
        if(!ws_open(p))problem(fn,"cannot prove a pure batch definition for watch '%s'",fn.s);
    } else if(hmode!=H_BATCH) {
        p->read=hderive(p,source);
        hprove(p,source);
        for(int i=0;i<p->n;i++) {
            HSlot s=p->slot[i];
            gen("U hs%d_%d=%uu;\n",a,i,(unsigned)(s.op==H_PRODUCT));
            if(undo) {
                if(hreversible(s.op))p->logevent=1;
                else ++p->record;
            }
        }
        p->record+=p->logevent;
        gen("U v%d=%s;\n",a,hvalue(p->read,a));
    } else {
        p->record=1;
        gen("U v%d=gb_fn%d((GbArray){NULL,0});\n",a,f->id);
    }
    if(p->record) {
        temporary_storage();
        gen("GbHistoryLog *ht%d=gb_log_new();U hn%d=0;\n",a,a);
    }
    bind_local((Field){id,TY_U32,a},0,UINT32_MAX);
    locals[nlocal-1].history=p;
    if(!editable && source && hexplain && !resolved) {
        hdescribe(id,p);
        if(hmode!=H_BATCH && source->size<=256)hwitness(p,source);
    }
}
static void hlog(HWatch *p) {
    int a=p->id,w=p->record;
    gen("U *logrow=gb_log_push(ht%d,&hn%d,%d);\n",a,a,w);
    if(hmode==H_BATCH || p->logevent)gen("logrow[0]=hx;\n");
    int pos=p->logevent;
    for(int i=0;p->undo && i<p->n;i++)if(!hreversible(p->slot[i].op))
        gen("logrow[%d]=hs%d_%d;\n",pos++,a,i);
}
// Evaluate all requested functions in a single pass over the old events.
// The input column is first even when irreversible slots share the log.
static void hscan(HWatch *p,int undo) {
    int a=p->id,any=0;
    for(int i=0;i<p->responses;i++) {
        HResponse r=p->response[i];
        if(!r.used || (undo && !r.inverse))continue;
        gen("U hr%d_%d=%uu;\n",a,i,(unsigned)(r.source->op==H_PRODUCT));
        any=1;
    }
    if(!any)return;
    gen("for(U hi=0;hi<hn%d;++hi){U hz=ht%d->data[(size_t)hi*%d];(void)hz;\n",a,a,p->record);
    for(int i=0;i<p->responses;i++) {
        HResponse r=p->response[i];
        if(!r.used || (undo && !r.inverse))continue;
        HExpr *src=r.source;
        const char *acc=fmtstr("hr%d_%d",a,i), *term=fmtstr("hv%d",i);
        gen("U %s=%s;\n",term,hscalar(src->left,a,src->id));
        gen("%s=%s;\n",acc,hcombine(src->op,acc,term));
    }
    gen("}\n");
}
static void history_change(Word op,int undo) {
    if(in_rank)problem(op,"cannot update a watch inside a producer");
    Word id=identifier();Local *v=lookup(id);HWatch *p=v->history;
    if(!p)problem(id,"expected a watch binding");
    if(p->editable) {ed_change(op,p,undo);return;}
    if(undo==2)problem(id,"replace requires a watch with edits");
    int a=p->id;
    if(undo) {
        if(!p->undo)problem(id,"undo is not allowed on this watch");
        expect(";");
        if(!p->record)return;
        gen("if(hn%d){U *logrow=ht%d->data+(size_t)(--hn%d)*%d;\n",a,a,a,p->record);
        if(p->logevent)gen("U hx=logrow[0];\n");
        hscan(p,1); // the removed event is already outside the strict prefix
    } else {
        expect(",");gen("{\n");Expr x=expression(1);require(op,x.type,TY_U32);expect(";");
        gen("U hx=%s;\n",x.value);
        hscan(p,0); // before pushing hx or changing any scalar slot
        if(p->record)hlog(p);
    }
    if(ws_cache[p->fn->id])ws_change(p,ws_cache[p->fn->id],undo);
    else if(hmode==H_BATCH)gen("v%d=gb_fn%d((GbArray){ht%d->data,hn%d});\n",a,p->fn->id,a,a);
    else {
        // Children refer only to earlier numbered slots. Append in reverse
        // order; undo in forward order so each inverse sees the old prefix.
        int pos=p->logevent;
        for(int j=0;j<p->n;j++) {
            int i=undo?j:p->n-1-j;
            HSlot s=p->slot[i];
            const char *target=fmtstr("hs%d_%d",a,i);
            if(undo && !hreversible(s.op))gen("%s=logrow[%d];\n",target,pos++);
            else {
                const char *k=hvalue(s.term,a);
                if(undo && s.op==H_SUM)gen("%s-=%s;\n",target,k);
                else gen("%s=%s;\n",target,hcombine(s.op,target,k));
            }
        }
        gen("v%d=%s;\n",a,hvalue(p->read,a));
    }
    gen("}\n");
}
