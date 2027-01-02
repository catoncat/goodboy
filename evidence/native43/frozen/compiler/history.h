#include "history_ir.h"
#include "history_plan.h"
#include "history_witness.h"
static const char *hvalue(HExpr *e,int id) {
    if(e->op==H_CONST)return fmtstr("%uu",e->id);
    if(e->op==H_VAR)return id?"hx":e->id?fmtstr("item%u",e->id):"x";
    if(e->op==H_STATE)return id?fmtstr("hs%d_%u",id,e->id):fmtstr("m%u",e->id);
    const char *a=hvalue(e->left,id);
    const char *b=hvalue(e->right,id);
    return fmtstr("(%s %s %s)",a,hnames[e->op],b);
}
static int hreversible(int op) {return op==H_SUM || op==H_PARITY;}
static void hdescribe(Word binding,HWatch *p) {
    fprintf(stderr,"watch %s = %s, %s\n",binding.s,p->fn->name.s,
        hmode==H_BATCH?"batch replay":hmode==H_SOURCE_ONLY?"source aggregates":"discovered");
    if(hmode==H_BATCH) {fprintf(stderr,"  retain all events, invoke the original batch function\n");return;}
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
static void history_declare(Word start) {
    if(in_rank)problem(start,"cannot open a watch inside a producer");
    Word id=identifier();expect("=");Word fn=identifier();
    Decl *f=find_decl(fn.s);
    if(!hsignature(f))problem(fn,"watch requires fn ([u32]) -> u32");
    int undo=eat("with");if(undo)expect("undo");expect(";");
    HWatch *p=take(sizeof *p);
    HExpr *source=hsource[f->id-1];
    if(!source)source=history_loops(f);
    if(!source)problem(fn,"cannot prove a pure batch definition for watch '%s'",fn.s);
    p->fn=f;p->undo=undo;
    int a=p->id=++serial;
    if(hmode!=H_BATCH) {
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
    if(hexplain && !resolved) {
        hdescribe(id,p);
        if(hmode!=H_BATCH && source->size<=256)hwitness(p,source);
    }
}
static void hlog(HWatch *p) {
    int a=p->id,w=p->record;
    gen("U *logrow=gb_log_push(ht%d,&hn%d,%d);\n",a,a,w);
    if(hmode==H_BATCH || p->logevent)gen("logrow[0]=hx;\n");
    int pos=p->logevent;
    for(int i=0;i<p->n;i++)if(!hreversible(p->slot[i].op))
        gen("logrow[%d]=hs%d_%d;\n",pos++,a,i);
}
static void history_change(Word op,int undo) {
    if(in_rank)problem(op,"cannot update a watch inside a producer");
    Word id=identifier();Local *v=lookup(id);HWatch *p=v->history;
    if(!p)problem(id,"expected a watch binding");
    int a=p->id;
    if(undo) {
        if(!p->undo)problem(id,"undo is not allowed on this watch");
        expect(";");
        if(!p->record)return;
        gen("if(hn%d){U *logrow=ht%d->data+(size_t)(--hn%d)*%d;\n",a,a,a,p->record);
        if(p->logevent)gen("U hx=logrow[0];\n");
    } else {
        expect(",");gen("{\n");Expr x=expression(1);require(op,x.type,TY_U32);expect(";");
        gen("U hx=%s;\n",x.value);
        if(p->record)hlog(p);
    }
    if(hmode==H_BATCH)gen("v%d=gb_fn%d((GbArray){ht%d->data,hn%d});\n",a,p->fn->id,a,a);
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
