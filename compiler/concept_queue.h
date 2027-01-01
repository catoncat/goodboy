// One shared operator agenda for all guidance experiments. A ranked slot
// receives one unary column and the 12 target observations, never labels.
#include "guide.h"
static double k_priority(const char *how,const char *policy,char op,const int64_t *x,const int64_t *y) {
    if(policy)return -(double)kd_score(policy,x,y);
    if(!strcmp(how,"fifo"))return 0;
    if(!strcmp(how,"short"))return guide(op,x,y);
    if(!strcmp(how,"cosine")) {
        double p=0,q=0;
        for(int i=0;i<KEX;i++){p+=(double)x[i]*y[i];q+=(double)x[i]*x[i];}
        return q?p*p/q:0;
    }
    if(!strcmp(how,"equal")) {
        int n=0;for(int i=0;i<KEX;i++)n+=x[i]==y[i];return n;
    }
    ob_fail("unknown guide");
}
static void k_agenda(KSearch *e,int end) {
    const char *how=getenv("GOODBOY_GUIDE"),*path=getenv("GOODBOY_POLICY");
    if((!how && !path)||k_stop(e))return;
    char policies[5][KLEN]={{0}};
    const char *ops="*+-mn";
    if(path) {
        FILE *f=fopen(path,"r");char line[128];
        if(!f || !fgets(line,sizeof line,f) || strcmp(line,"GBP1\n"))ob_fail("bad policy");
        while(fgets(line,sizeof line,f)) {
            char code,body[KLEN],tail;
            if(sscanf(line,"%c %95s %c",&code,body,&tail)!=2 || !strchr(ops,code))ob_fail("bad ranking code");
            k_valid(body);strcpy(policies[strchr(ops,code)-ops],body);
        }
        fclose(f);
    }
    double prior[10];
    int dc=how && (!strcmp(how,"dclog") || !strcmp(how,"dcmean"));
    if(dc) {
        const char *p=getenv("GOODBOY_PRIOR");if(!p)ob_fail("expected ten log probabilities");
        for(int j=0;j<10;j++) {
            char *tail;prior[j]=strtod(p,&tail);
            if(tail==p || !(prior[j]<=0 && prior[j]>=-10000))ob_fail("invalid log probability");
            p=tail;
        }
    }
    for(int k=0;k<5 && !k_stop(e);k++) {
        if(path && !policies[k][0])continue;
        double best[KD_TAKE];int idx[KD_TAKE],n=0;
        for(int i=0;i<end && !k_stop(e);i++) {
            e->tries++;
            double score=0;
            if(dc) {
                const char *alphabet="*+-mnaxy01",*s=e->terms[i].expr;
                for(int j=0;s[j];j++)score+=prior[strchr(alphabet,s[j])-alphabet];
                if(!strcmp(how,"dcmean"))score/=(double)strlen(s);
            } else score=k_priority(how,path?policies[k]:NULL,ops[k],e->terms[i].v,e->goal.v);
            int j=n;
            while(j>0 && score>best[j-1]) {
                if(j<KD_TAKE){best[j]=best[j-1];idx[j]=idx[j-1];}
                j--;
            }
            if(j<KD_TAKE){best[j]=score;idx[j]=i;if(n<KD_TAKE)++n;}
        }
        char body[4]={ops[k],'x','y',0};
        for(int i=0;i<n;i++)for(int j=0;j<=(ops[k]=='-'?n-1:i);j++)
            k_try(e,body,idx[i],idx[j],1);
    }
}
