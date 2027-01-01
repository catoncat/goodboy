// Diagnostic terms are bounded, even for DAGs with exponential tree size.
static void gd_print_expr(const GbGuess *g,Decl *fn,int id,int *budget) {
    static const char *const symbol[]={"","","+","-","*","&","|","^","<<",">>","%","/","==","<","?"};
    if(--*budget<0) {fputs("...",stderr);return;}
    GbNode v=g->node[id];
    if(v.op==GP_ARG)fputs(fn->fields[v.imm].name.s,stderr);
    else if(v.op==GP_LIT)fprintf(stderr,"%uu",v.imm);
    else {
        fputc('(',stderr);
        gd_print_expr(g,fn,v.a,budget);
        fprintf(stderr," %s ",symbol[v.op]);
        gd_print_expr(g,fn,v.b,budget);
        if(v.op==GP_IF) { fputs(" : ",stderr);gd_print_expr(g,fn,v.c,budget); }
        fputc(')',stderr);
    }
}
static void gd_point(Decl *d,const uint32_t *x) {
    for(int i=0;i<d->nargs;i++)
        fprintf(stderr,"%s%s=%u",i?", ":"",d->fields[i].name.s,x[i]);
}
