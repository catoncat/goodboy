// Mark the whole reachable type graph. Immutable strings need no relocation.
// Opaque library resources have no general value-copy contract.
static unsigned char snapshot_types[GB_TYPES];
static void snapshot_type(Word w,int t) {
    if (t<=TY_STR || snapshot_types[t]) return;
    if (t<TY_FIXED) problem(w,"cannot snapshot a resource of type %s",ty[t].name);
    snapshot_types[t]=1;
    if (ty[t].element) snapshot_type(w,ty[t].element);
    else {
        Decl *d=ty[t].record;
        for (int i=0;i<d->nargs;++i) snapshot_type(w,d->fields[i].type);
    }
}
static void snapshot_visitors(void) {
    int any=0;
    for (int t=TY_FIXED;t<ntypes;++t) if (snapshot_types[t]) {
        if (!any++) gen("#include \"gb_snapshot.h\"\n");
        gen("static void gb_walk%d(GbCopies*,void*);\n",t);
    }
    for (int t=TY_FIXED;t<ntypes;++t) if (snapshot_types[t]) {
        gen("static void gb_walk%d(GbCopies *s,void *p){\n",t);
        int e=ty[t].element;
        if (e) gen("gb_follow(s,p,sizeof(%s),%s);\n",ty[e].c,
                   snapshot_types[e]?fmtstr("gb_walk%d",e):"NULL");
        else {
            Decl *d=ty[t].record;
            gen("(void)s;(void)p;\n");
            for (int i=0;i<d->nargs;++i) {
                Field f=d->fields[i];
                if (snapshot_types[f.type])
                    gen("gb_walk%d(s,&((%s*)p)->f%d);\n",f.type,ty[t].c,f.id);
            }
        }
        gen("}\n");
    }
}
