#include "edit_words.h"
#include "edit_delta.h"
#include "edit_forest.h"
#include "edit_affine.h"
#include "edit_scan.h"

// Per source definition, not per watch or replay pass. Store only the width
// of the computed summary. A negative width denotes pure batch replay.
static int ed_width[GB_DECLS+1];
static int ed_plan(Decl *f,HExpr *source) {
    int id=f->id;
    if(ed_width[id])return ed_width[id];
    Code helpers={0}, *old=sink;
    sink=&helpers;
    int words=0;
    int delta=source && hmode==H_DISCOVER && !ed_tree_only && ed_delta(f,source);
    int known=delta;
    if(source && !known && hmode==H_DISCOVER)
        known=(!ed_tree_only && ed_forest(f,source,id,&words)) || ed_words(f,source,id,&words);
    if(!source)known=ed_scan(f,id,&words) || ed_affine(f,id,&words);
    WsPlan tmp={0};
    if(!source && !known && !ws_read(f,&tmp))problem(f->name,"cannot prove a pure batch definition for editable watch '%s'",f->name.s);
    if(delta) {
        words=ed_moments[id];
        sink=&program;
        gen("%s",helpers.s);
    } else if(!known || hmode!=H_DISCOVER) {
        words=-1;
        if(hexplain)fprintf(stderr,"edit %s: batch replay, %s\n",f->name.s,
            hmode==H_DISCOVER?"no compact proof":"explicit baseline");
    } else {
        if(words<1 || words>128)problem(f->name,"invalid edit summary width");
        sink=&program;
        gen("#include \"edit_tree.h\"\n%s",helpers.s);
        if(hexplain)fprintf(stderr,"edit %s: %d words/node, ordered point updates\n",f->name.s,words);
    }
    free(helpers.s);
    sink=old;
    return ed_width[id]=words;
}
static void ed_open(HWatch *p,HExpr *source) {
    int a=p->id,id=p->fn->id;
    int words=ed_plan(p->fn,source);
    temporary_storage();
    if(ed_moments[id]) {
        gen("GbHistoryLog *ht%d=gb_log_new();U hn%d=0;\n",a,a);
        gen("U em%d[%d]={%uu},v%d=em%d[0];\n",a,words,ed_seed[id],a,a);
    } else if(words<0) {
        gen("GbHistoryLog *ht%d=gb_log_new();U hn%d=0;\n",a,a);
        gen("U v%d=gb_fn%d((GbArray){NULL,0});\n",a,id);
    } else {
        gen("GbEditTree *et%d=gb_edit_new(%du,ed_empty%d,ed_leaf%d,ed_merge%d);\n",a,words,id,id,id);
        gen("U v%d=ed_read%d(gb_edit_root(et%d));\n",a,id,a);
    }
}
static void ed_change(Word op,HWatch *p,int kind) {
    int a=p->id,id=p->fn->id;
    gen("{\n");
    if(kind==2) {
        expect(",");
        Expr i=expression(1);require(op,i.type,TY_U32);
        gen("U ei=%s;\n",i.value);
    }
    if(kind!=1) {
        expect(",");
        Expr x=expression(1);require(op,x.type,TY_U32);
        gen("U ex=%s;\n",x.value);
    }
    expect(";");
    if(ed_moments[id])ed_update_delta(id,a,kind);
    else if(ed_width[id]<0) {
        if(kind==2)gen("ht%d->data[rc_index(ei,hn%d)]=ex;\n",a,a);
        else if(kind==1)gen("if(hn%d)--hn%d;\n",a,a);
        else gen("*gb_log_push(ht%d,&hn%d,1)=ex;\n",a,a);
        gen("v%d=gb_fn%d((GbArray){ht%d->data,hn%d});\n",a,id,a,a);
    } else {
        if(kind==2)gen("gb_edit_replace(et%d,ei,ex);\n",a);
        else if(kind==1)gen("gb_edit_undo(et%d);\n",a);
        else gen("gb_edit_append(et%d,ex);\n",a);
        gen("v%d=ed_read%d(gb_edit_root(et%d));\n",a,id,a);
    }
    gen("}\n");
}
