// "rank" learns frequencies. "merge" learns a *subsequence* of the same
// search, deleting only actions whose output was already made available.
// Inputs to these experiments are trusted local files, never executable code.
#include "experience.h"
#include "reflect.h"
typedef struct {
    EProgram program;
    unsigned char veto[ES_PAIRS];
    unsigned char heat[ES_POINTS];
    int planned;
} EsState;

static void es_init(EsState *s) {
    EsLine *all=calloc(ES_TOTAL,sizeof *all);
    if(!all)ob_fail("out of memory");
    es_catalog(&s->program.stats,&s->program,all);
    free(all);s->planned=1;
}
static void es_load(EsState *s,const char *name) {
    memset(s,0,sizeof *s);
    if(!strcmp(name,"-"))return;
    FILE *f=fopen(name,"rb");
    if(!f)ob_fail("cannot open experience");
    if(fread(s->program.stats.visits,1,42,f)!=42)ob_fail("incomplete experience");
    for(int i=0;i<42;i++)if(s->program.stats.visits[i]>6)ob_fail("bad frequency");
    if(fgetc(f)!=EOF){
        char magic[3];
        if(fread(magic,1,3,f)!=3 || memcmp(magic,"EQ1",3) ||
           fread(s->program.omit,1,ES_PAIRS,f)!=ES_PAIRS ||
           fread(s->veto,1,ES_PAIRS,f)!=ES_PAIRS ||
           fread(s->heat,1,ES_POINTS,f)!=ES_POINTS ||
           fgetc(f)!=EOF)ob_fail("invalid experience plan");
        for(int i=0;i<ES_PAIRS;i++)if((s->program.omit[i]|s->veto[i])>63 ||
            (s->program.omit[i]&s->veto[i]))ob_fail("bad plan instruction");
        es_init(s);
    }
    if(ferror(f)||fclose(f))ob_fail("experience read failure");
}
static void es_save(const EsState *s,const char *name){
    FILE *f=fopen(name,"wbx");
    if(!f)ob_fail("expected a fresh experience path");
    fwrite(s->program.stats.visits,1,42,f);
    if(s->planned){
        fwrite("\nEQ1",1,4,f);
        fwrite(s->program.omit,1,ES_PAIRS,f);
        fwrite(s->veto,1,ES_PAIRS,f);
        fwrite(s->heat,1,ES_POINTS,f);
    }
    if(ferror(f)||fclose(f))ob_fail("experience write failure");
}
static int es_triple(int64_t *x,int64_t *y,int64_t *z){
    int n=scanf("%" SCNd64 "%" SCNd64 "%" SCNd64,x,y,z);
    if(n==EOF&&!ferror(stdin))return 0;
    if(n!=3||*x< -28||*x>28||*y< -28||*y>28||*z< -1000000000||*z>1000000000)
        ob_fail("expected x,y in [-28,28], z in [-1000000000,1000000000]");
    return 1;
}
static void es_lesson(EsState *s,const EsLog *log,int task){
    int checked=0;
    for(int i=0;i<log->count && checked<12;i++){
        const EsCollision *r=log->row+i;
        unsigned char bit=(unsigned char)(1u<<r->code);
        int j=r->slot;
        if((s->program.omit[j]|s->veto[j])&bit)continue;
        int at=es_equality(r->before,r->after);checked++;
        if(at<0)s->program.omit[j]|=bit;
        else{
            s->veto[j]|=bit;
            for(int p=0;p<ES_POINTS;p++)
                if(s->heat[p]<255 && es_value(r->before,p)!=es_value(r->after,p))s->heat[p]++;
        }
        fprintf(stderr,"%d,%s,%s,%d,%d,%s,%d\n",task,r->before,r->after,j,r->code,at<0?"reuse":"reject",at);
    }
}
static int es_questions(EsState *s){
    int used[2]={-1,-1};
    for(int k=0;k<2;k++){
        int merit=-1;
        for(int p=0;p<ES_POINTS;p++){
            if(!s->heat[p]||p==used[0])continue;
            int x=p/57-28,y=p%57-28;
            int rank=2000*(int)s->heat[p]-x*x-y*y;
            if(rank>merit){merit=rank;used[k]=p;}
        }
        if(used[k]>=0)printf("%d %d\n",used[k]/57-28,used[k]%57-28);
    }
    return fflush(stdout)!=0;
}
static void es_text(const char *outname,const char *term){
    FILE *f=fopen(outname,"wx");if(!f)ob_fail("expected a fresh output path");
    KBook b={0};k_emit(f,&b,term);
    if(ferror(f)||fclose(f))ob_fail("program write failed");
}
static int es_cli(int argc,char **argv){
    int study=!strcmp(argv[1],"--study");
    int merge=study&&argc>=3&&!strcmp(argv[2],"merge");
    int infer=!strcmp(argv[1],"--infer");
    if((study && ((argc!=5&&argc!=6)||(!merge&&strcmp(argv[2],"rank"))))||
       (infer && argc!=3 && argc!=4)||
       (!strcmp(argv[1],"--questions")&&argc!=3)||
       (!strcmp(argv[1],"--reflect")&&argc!=5))
        ob_fail("expected study rank|merge DB NEW [ROWS], infer DB [OUTPUT], questions DB or reflect DB NEW active|random");
    EsState s;es_load(&s,argv[study?3:2]);
    if(!strcmp(argv[1],"--questions"))return es_questions(&s);
    if(!strcmp(argv[1],"--reflect")){
        if(s.planned)ob_fail("reflect starts with a rank snapshot or -");
        if(strcmp(argv[4],"random")&&strcmp(argv[4],"active"))ob_fail("expected random or active");
        EsMemory initial=s.program.stats;
        es_reflect(&initial,&s.program,!strcmp(argv[4],"random"),ES_LIMIT,stdout);
        s.planned=1;es_save(&s,argv[3]);return fflush(stdout)!=0;
    }
    int rows=128;
    if(study){
        if(argc==6){
            char *tail;long r=strtol(argv[5],&tail,10);
            if(*tail||r<128||r>3261)ob_fail("expected 128..3261 training rows");
            rows=(int)r;
        }
        if(!merge&&s.planned)ob_fail("rank expects an unplanned snapshot");
        if(merge&&!s.planned)es_init(&s);
        if(merge)fprintf(stderr,"task,action,earlier,slot,code,decision,witness\n");
    }
    KSearch *e=es_engine();
    EsLog *log=merge?calloc(1,sizeof *log):NULL;if(merge&&!log)ob_fail("out of memory");
    int tasks=0;
    for(;;){
        int64_t *x=e->terms[0].v,*y=e->terms[1].v,*z=e->goal.v;
        if(!es_triple(x,y,z))break;
        for(int j=1;j<KEX;j++)if(!es_triple(x+j,y+j,z+j))ob_fail("incomplete input");
        if(log)log->count=0;
        if(tasks++)memset(e->slots,0,sizeof e->slots);
        e->tries=e->done=e->n=0;
        clock_t start=clock();
        es_query(&s.program.stats,e,s.planned?&s.program:NULL,log);
        long long us=(long long)((clock()-start)*1000000.0/CLOCKS_PER_SEC);
        const char *term=e->done?e->solution.expr:"?";
        int valid=e->done;
        if(valid)k_valid(term);
        for(int j=0;j<(study?rows:KEX);j++){
            int64_t a,b,c;int ok=1;
            if(j<KEX){a=x[j];b=y[j];c=z[j];}
            else if(!es_triple(&a,&b,&c))ob_fail("incomplete certificate");
            if(valid&&(k_eval(term,a,b,&ok)!=c||!ok))valid=0;
        }
        if(merge)es_lesson(&s,log,tasks);
        else if(study)es_update(&s.program.stats,term,valid,x,y,z);
        if(!study&&e->done&&!valid)ob_fail("invalid projection");
        printf("%s %d %lld %d\n",term,e->tries,us,valid);
        if(infer&&argc==4){
            int64_t a,b,c;
            if(es_triple(&a,&b,&c))ob_fail("one problem per output file");
            if(valid)es_text(argv[3],term);
            break;
        }
    }
    free(e);free(log);
    if(!tasks)ob_fail("empty input");
    if(study)es_save(&s,argv[4]);
    return fflush(stdout)!=0;
}
