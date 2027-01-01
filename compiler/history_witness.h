// Optional diagnostics, not the proof. Search small histories over 1..4
// for two equal current observations that cease to agree after one edit,
// or equal complete append states distinguished by a pop and an extension.
static uint32_t hinterpret(HWatch *p,HExpr *e,const uint32_t *xs,int n,uint32_t *event,const uint32_t *m) {
    if(e->op==H_VAR)return event[e->id];
    if(e->op==H_CONST)return e->id;
    if(e->op==H_STATE)return m[e->id];
    if(e->op==H_RESPONSE) {
        HExpr *scan=p->response[e->id].source;
        event[scan->id-1]=event[e->left->id];
        return hinterpret(p,scan,xs,n,event,NULL);
    }
    if(e->op>=H_SUM) {
        uint32_t acc=e->op==H_PRODUCT;
        for(int i=0;i<n;i++) {
            event[e->id]=xs[i];
            uint32_t y=hinterpret(p,e->left,xs,i,event,m);
            if(e->op==H_SUM)acc+=y;
            if(e->op==H_PRODUCT)acc*=y;
            if(e->op==H_PARITY)acc^=y;
            if(e->op==H_MAXIMUM && y>acc)acc=y;
        }
        return acc;
    }
    uint32_t a=hinterpret(p,e->left,xs,n,event,m);
    uint32_t b=hinterpret(p,e->right,xs,n,event,m);
    switch(e->op) {
        case H_ADD:return a+b;
        case H_SUB:return a-b;
        case H_MUL:return a*b;
        case H_OR:return a|b;
        case H_AND:return a&b;
        default:return a^b;
    }
}
typedef struct {
    uint32_t m[H_SLOTS],score,later[5],removed[5];
} HWitness;
static void hwitness(HWatch *p,HExpr *original) {
    int visible=0,undo=!p->undo;
    // Distinct histories cannot have identical full append state when their
    // input log is part of a live response. Equal scalar slots alone mislead.
    for(int k=0;k<p->responses;k++)if(p->response[k].used)undo=1;
    for(int len=1,size=4;len<=3 && !(visible && undo);len++,size*=4) {
        HWitness words[64]={0};
        for(int i=0;i<size;i++) {
            HWitness *w=words+i;
            uint32_t word[4]={0},env[H_DEPTH+1]={0};
            for(int k=0;k<p->n;k++)w->m[k]=p->slot[k].op==H_PRODUCT;
            int code=i;
            for(int j=len-1;j>=0;j--){word[j]=(uint32_t)(1+code%4);code/=4;}
            for(int j=0;j<len;j++) {
                env[0]=word[j];
                for(int k=p->n-1;k>=0;k--) {
                    HSlot t=p->slot[k];uint32_t v=hinterpret(p,t.term,word,j,env,w->m);
                    if(t.op==H_SUM)w->m[k]+=v;
                    if(t.op==H_PRODUCT)w->m[k]*=v;
                    if(t.op==H_PARITY)w->m[k]^=v;
                    if(t.op==H_MAXIMUM && v>w->m[k])w->m[k]=v;
                }
            }
            w->score=hinterpret(p,original,word,len,env,NULL);
            if(w->score!=hinterpret(p,p->read,word,0,env,w->m))
                problem(*at,"history diagnostic disagrees with batch evaluation");
            for(int x=1;x<=4;x++) {
                word[len]=x;w->later[x]=hinterpret(p,original,word,len+1,env,NULL);
            }
            w->removed[0]=hinterpret(p,original,word,len-1,env,NULL);
            for(int x=1;x<=4;x++) {
                word[len-1]=x;w->removed[x]=hinterpret(p,original,word,len,env,NULL);
            }
        }
        for(int pop=0;pop<2;pop++)for(int x=pop?0:1;x<=4;x++)
            for(int i=0;i<size;i++)for(int j=0;j<i;j++) {
                if((pop?undo:visible) || words[i].score!=words[j].score)continue;
                if(pop && memcmp(words[i].m,words[j].m,p->n*sizeof(uint32_t)))continue;
                uint32_t a=pop?words[j].removed[x]:words[j].later[x];
                uint32_t b=pop?words[i].removed[x]:words[i].later[x];
                if(a==b)continue;
                fprintf(stderr,"  bounded witness: ");
                for(int k=0;k<2;k++) {
                    int num=k?i:j;
                    for(int t=len-1;t>=0;t--)fprintf(stderr,"%d",1+((num>>(2*t))&3));
                    if(!k)fprintf(stderr," and ");
                }
                fprintf(stderr," both %u, ",words[i].score);
                if(pop)fprintf(stderr,"same append state, undo ");
                if(x)fprintf(stderr,"append %d ",x);
                fprintf(stderr,"=> %u and %u\n",a,b);
                if(pop)undo=1;else visible=1;
            }
    }
}
