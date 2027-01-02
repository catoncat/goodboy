// The policy search itself is written in Goodboy. Derive equality and a hash
// from the author's State. Never compare C padding, array pointers or handles.
// Only a flat value may cross a speculative step. The first module is the
// trusted action library. Check other modules before invoking the synthesizer.
static int action_shape(int live) {
    if(nmodule<2) {fputs("goodboy: plan needs model sources\n",stderr);return 1;}
    for(int i=1;i<nmodule;i++) {
        for(Word *w=modules[i].data;*w->s;w++) {
            const char *s=w->s;
            if(!strncmp(s,"ap_",3) || equal(s,"main") || equal(s,"job") ||
               equal(s,"print") || equal(s,"write") || equal(s,"read_line") ||
               equal(s,"cpu_us") || equal(s,"eof") || equal(s,"temp_file") || equal(s,"file_write") ||
               equal(s,"file_rewind") || equal(s,"file_read_line") ||
               equal(s,"file_eof") || equal(s,"file_close"))
                problem(*w,"'%s' not allowed in plan rules",s);
        }
    }
    register_decls();
    Decl *d=find_decl("State");
    if(!d || d->kind!=D_STRUCT)
        problem(modules[1].data[0],"plan requires struct State");
    fputs("fn ap_equal(x: State,y: State) -> bool {\n",stdout);
    for(int i=0;i<d->nargs;i++) {
        Field f=d->fields[i];
        if(f.type!=TY_U32 && f.type!=TY_INT && f.type!=TY_BOOL && f.type!=TY_STR)
            problem(f.name,"State fields must be u32, int, bool or str");
        printf("if x.%s != y.%s { return false; }\n",f.name.s,f.name.s);
    }
    fputs("return true;\n}\nfn ap_hash(x: State) -> u32 {\nvar h=2166136261u;\n",stdout);
    for(int i=0;i<d->nargs;i++) {
        Field f=d->fields[i];
        const char *s=f.name.s;
        if(f.type==TY_BOOL)printf("h=h*16777619u; if x.%s { h=h^1u; }\n",s);
        else {
            const char *fmt=f.type==TY_INT?"u32(x.%s)":f.type==TY_STR?"fnv1a(x.%s)":"x.%s";
            printf("h=(h^%s)*16777619u;\n",fmtstr(fmt,s));
        }
    }
    fputs("return h;\n}\n",stdout);
    if(live!=2)printf("fn main() -> int { return ap_start(%s); }\n",live?"true":"false");
    return ferror(stdout)!=0;
}

// The only permitted wire format is version 91, 92 or 93 followed by seven pairs
// of two-digit instructions. Reject malformed and unreachable slots too.
static int action_memory(const char *path) {
    FILE *f=fopen(path,"rb");
    if(!f){perror(path);return 1;}
    char buf[33];
    size_t n=fread(buf,1,sizeof buf,f);
    int bad=ferror(f); fclose(f);
    if(n && buf[n-1]=='\n') { n--; if(n && buf[n-1]=='\r')n--; }
    if(bad || n!=30 || buf[0]!='9' || (buf[1]<'1' || buf[1]>'3'))goto invalid;
    for(int i=0;i<30;i++)if(buf[i]<'0' || buf[i]>'9')goto invalid;
    for(int i=2;i<30;i+=4) {
        int op=10*(buf[i]-'0')+(buf[i+1]-'0');
        int arg=10*(buf[i+2]-'0')+(buf[i+3]-'0');
        if(op==99 ? (arg==20 || arg>=(buf[1]=='3'?26:20)) : (i>=14 || op>=(buf[1]=='2'?16:5) || arg>64))goto invalid;
    }
    buf[n]=0;
    puts(buf);
    return 0;
invalid:
    fprintf(stderr,"goodboy: invalid search memory: %s\n",path);
    return 1;
}
