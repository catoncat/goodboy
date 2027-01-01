// Turn compressed solutions into plain, callable Goodboy. Only substitute
// whole subtrees. A rule definition may call strictly older active rules.
static void k_name(FILE *f,const char *s) {
    fputs("concept_",f);
    for(;*s;s++)fputc(*s=='+'?'p':*s=='-'?'s':*s=='*'?'t':*s,f);
}
static int k_match(const char *body,const char *s,const char **arg) {
    if(k_span(body)>k_span(s))return 0;
    for(;*body;body++) {
        if(*body=='x' || *body=='y') {
            int j=*body=='y',n=k_span(s);
            if(arg[j] && (k_span(arg[j])!=n || memcmp(arg[j],s,n)))return 0;
            arg[j]=s;s+=n;
        } else if(*body!=*s++)return 0;
    }
    return 1;
}
typedef struct {FILE *f; KBook *book; int needed[KMAX];} KCode;
static void k_render(KCode *code,const char *s,int ceiling) {
    FILE *f=code->f;
    int arity=k_arity(*s);
    if(!arity){if(f)fputc(*s,f);return;}
    KRule *pick=NULL; const char *args[2]={NULL,NULL};
    int size=0;
    for(int i=0;i<code->book->active;i++) {
        KRule *r=code->book->rules+i;
        int n=(int)strlen(r->body),born=r->born?r->born:r->first;
        const char *a[2]={NULL,NULL};
        if(n<2 || born>=ceiling || n<=size || !k_match(r->body,s,a))continue;
        size=n;pick=r;args[0]=a[0];args[1]=a[1];
    }
    if(pick) {
        if(!code->needed[pick-code->book->rules])code->needed[pick-code->book->rules]=1;
        if(f){k_name(f,pick->body);fputc('(',f);}
        if(args[0])k_render(code,args[0],ceiling);
        if(args[1]) {
            if(f && args[0])fputs(", ",f);
            k_render(code,args[1],ceiling);
        }
    } else {
        if(f)fputs(*s=='a'?"gbMag(":*s=='m'?"gbMax(":*s=='n'?"gbMin(":"(",f);
        k_render(code,s+1,ceiling);
        if(arity==2) {
            if(f)fprintf(f," %c ",*s=='m'||*s=='n'?',':*s);
            k_render(code,s+1+k_span(s+1),ceiling);
        }
    }
    if(f)fputc(')',f);
}
static void k_emit(FILE *f,KBook *b,const char *s) {
    KCode code={.book=b};
    if(s)k_render(&code,s,INT_MAX);
    else for(int i=0;i<b->active;i++)code.needed[i]=1;
    int changed=1;
    while(changed) {
        changed=0;
        for(int i=0;i<b->active;i++)if(code.needed[i]==1) {
            KRule *r=b->rules+i;
            code.needed[i]=2;
            k_render(&code,r->body,r->born?r->born:r->first);changed=1;
        }
    }
    code.f=f;
    fputs("fn gbMag(x: int) -> int { if x < 0 { return -x; } return x; }\n"
          "fn gbMax(x: int, y: int) -> int { if x > y { return x; } return y; }\n"
          "fn gbMin(x: int, y: int) -> int { if x < y { return x; } return y; }\n",f);
    for(int i=0;i<b->active;i++)if(code.needed[i]) {
        KRule *r=b->rules+i;
        int x=strchr(r->body,'x')!=NULL,y=strchr(r->body,'y')!=NULL;
        fprintf(f,"// %s   first %d   shared %d   support %d\nfn ",r->body,r->first,r->born,r->support);
        k_name(f,r->body);
        fprintf(f,"(%s%s%s) -> int {\n    return ",x?"x: int":"",x&&y?", ":"",y?"y: int":"");
        k_render(&code,r->body,r->born?r->born:r->first);
        fputs(";\n}\n",f);
    }
    if(!s)return;
    fputs("fn predict(x: int, y: int) -> int {\n    return ",f);
    k_render(&code,s,INT_MAX);
    fputs(";\n}\nfn main() {\n"
          "    while true {\n"
          "        let a = read_line();\n"
          "        if eof() { break; }\n"
          "        let b = read_line();\n"
          "        if eof() { panic(\"missing second input\"); }\n"
          "        print(show(predict(parse(a), parse(b))));\n"
          "    }\n}\n",f);
}
