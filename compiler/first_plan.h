// The answer may be hard to express but a cheaper way to ask the question
// can still be proved. Reuse the ordinary lowered predicate, including its
// lazy blocks, in either search. Its original loop remains the fallback.
typedef struct { int id; const char *statements,*condition; } GdPredicate;
static GdPredicate gd_pred;
enum { GD_SPLIT=1, GD_STRIDE };
typedef struct { int kind; uint32_t step,bias,w[4]; } GdSchedule;

static int gd_plan(Decl *d,const GdProg *p,const GdBox *b,GdSchedule *plan) {
    const GbFacts *f=&b->facts;
    unsigned n=(unsigned)f->total,linear=n,checks=0;
    for(unsigned i=0;i<n;i++)linear+=b->truth[i];
    int cuts=1;
    if(hexplain)fputs("  propose search: predicate partitions the remaining interval\n",stderr);
    // Check precisely the probes the emitted loop would execute. Some
    // predicates trap after the first solution. Never speculate past one.
    for(unsigned i=0;i<n && cuts;i++) {
        uint32_t lo=0,hi=p->limit-1;
        while(lo<hi) {
            if((unsigned)p->n>gd_verify_left)return 0;
            gd_verify_left-=(unsigned)p->n;
            uint32_t mid=(lo+hi)/2u,ok=0;
            ++checks;
            int safe=gd_value(p,b->input[i],mid,&ok);
            if(!safe || !!ok!=(b->truth[i]<=mid)) {
                if(hexplain) {
                    fputs("  reject split at ",stderr);gd_point(d,b->input[i]);
                    fprintf(stderr," probe=%u first=%u %s\n",mid,b->truth[i],safe?"hole":"would trap");
                }
                cuts=0;break;
            }
            if(ok)hi=mid;else lo=mid+1u;
        }
        if(cuts && lo!=b->truth[i])return 0;
    }
    if(cuts && 4u*checks<=3u*linear)plan->kind=GD_SPLIT;
    else {
        // Start with an affine prediction. A mismatch can leave a useful
        // invariant. Every surviving step must divide every prediction error.
        int w[4]={0},jump=1,bias=(int)b->truth[0];
        for(int j=f->arity;j-->0;) {
            if(f->dim[j]>1)w[j]=(int)b->truth[jump]-bias;
            jump*=(int)f->dim[j];
        }
        uint32_t stride=0;
        for(unsigned i=0;i<n;i++) {
            int error=(int)b->truth[i]-bias;
            for(int j=0;j<f->arity;j++)error-=w[j]*(int)b->input[i][j];
            if(!error)continue;
            uint32_t next=gd_gcd(stride,(uint32_t)abs(error));
            if(hexplain && stride!=next) {
                fputs("  revise stride at ",stderr);gd_point(d,b->input[i]);
                fprintf(stderr," error=%d step=%u\n",error,next);
            }
            stride=next;
            if(stride==1)return 0;
        }
        if(stride<2 || stride>=p->limit)return 0;
        plan->step=stride;
        plan->bias=(uint32_t)bias%stride;
        for(int j=0;j<f->arity;j++)plan->w[j]=(uint32_t)((w[j]%(int)stride+(int)stride)%(int)stride);
        // A subsequence of the original scan, guaranteed to contain its
        // first successful index. Every visited predecessor was proved safe.
        checks=0;
        for(unsigned i=0;i<n;i++) {
            uint32_t start=plan->bias;
            for(int j=0;j<f->arity;j++)start+=b->input[i][j]*plan->w[j];
            if(start%stride!=b->truth[i]%stride)return 0;
            checks+=1+b->truth[i]/stride;
        }
        if(4u*(checks+2u*n)>3u*linear)return 0;
        plan->kind=GD_STRIDE;
    }
    if(hexplain)fprintf(stderr,"  install search %s verified=%u/%u predicate_calls=%u/%u\n",
           plan->kind==GD_SPLIT?"split":"stride",n,n,checks,linear);
    return 1;
}
static void gd_emit_plan(Decl *d,const GdProg *p,const GdSchedule *s) {
    if(s->kind==GD_SPLIT) {
        gen("U glo=0u,ghi=%uu;while(glo<ghi){U v%d=(glo+ghi)/2u;\n",p->limit-1u,gd_pred.id);
        gen("%sif(%s)ghi=v%d;else glo=v%d+1u;\n}\nreturn glo;\n",
            gd_pred.statements,gd_pred.condition,gd_pred.id,gd_pred.id);
    } else {
        gen("for(U v%d=(%uu",gd_pred.id,s->bias);
        for(int j=0;j<d->nargs;j++)if(s->w[j])gen("+%uu*v%d",s->w[j],d->fields[j].id);
        gen(")%%%uu;v%d<%uu;v%d+=%uu){\n",s->step,gd_pred.id,p->limit,gd_pred.id,s->step);
        gen("%sif(%s)return v%d;\n}\n",gd_pred.statements,gd_pred.condition,gd_pred.id);
    }
}
