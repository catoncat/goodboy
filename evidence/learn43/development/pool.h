// A first attempt: treat previously proven terms as extra witnesses.
typedef struct { int n; char words[480][24]; } Memory;
static void update(Memory *m,const char *s,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(;*s;s++){
        int len=k_span(s),i=0;
        if(len<=4||len>=24)continue;
        while(i<m->n&&(strncmp(s,m->words[i],len)||m->words[i][len]))i++;
        if(i==m->n&&i<480){
            memcpy(m->words[i],s,len);m->n++;
        }
    }
}
static void basis(KSearch *e) {
    for(int i=0;i<4;i++){
        int p=k_find(e,e->terms+i);if(p<0)e->slots[-1-p]=i+1;
        e->n=i+1;++e->tries;
        if(!memcmp(e->goal.v,e->terms[i].v,sizeof e->goal.v)){e->done=1;e->solution=e->terms[i];return;}
    }
    static const char *op[]={"+xy","-xy","-yx","*xy","mxy","nxy"};
    for(int len=2;len<=5&&!k_stop(e);len++){
        int n=e->n;
        for(int i=0;i<n;i++){
            int a=strlen(e->terms[i].expr);
            if(a==len-1)k_try(e,"ax",i,0,1);
            if(a>=len-1)continue;
            for(int j=0;j<=i;j++)if(a+(int)strlen(e->terms[j].expr)+1==len){
                for(int k=0;k<6;k++)k_try(e,op[k],i,j,1);
            }
        }
    }
}
static void pairs(KSearch *e) {
    int count=e->n;
    for(int i=0;i<count&&!k_stop(e);i++){
        k_demand(e,i);if(k_stop(e))return;
        KTerm q;int k=0;e->tries++;
        for(;k<12;k++){
            int64_t v=e->terms[i].v[k],g=e->goal.v[k];
            if(!v){if(g)break;q.v[k]=0;}
            else if(v==-1&&g==INT64_MIN)break;
            else if(g%v)break;else q.v[k]=g/v;
        }
        if(k==12){int j=k_find(e,&q);if(j>=0)k_try(e,"*xy",i,j,1);}
    }
    for(int mode=0;mode<2&&!k_stop(e);mode++){
        int idx[2500],masks[2500],n=0;
        for(int i=0;i<count&&!k_stop(e)&&n<2500;i++){
            int mask=0,k=0;e->tries++;
            for(;k<12;k++){
                int64_t v=e->terms[i].v[k],g=e->goal.v[k];
                if(mode?v<g:v>g)break;
                if(v==g)mask|=1<<k;
            }
            if(k!=12||!mask)continue;
            for(int j=0;j<n&&!k_stop(e);j++){
                e->tries++;
                if((masks[j]|mask)==4095)k_try(e,mode?"nxy":"mxy",idx[j],i,1);
            }
            idx[n]=i;masks[n++]=mask;
        }
    }
}
static void query(const Memory *m,KSearch *e) {
    basis(e);if(e->done)return;
    for(int i=0;i<m->n&&!k_stop(e);i++){
        k_try(e,m->words[i],0,1,1);
        k_try(e,m->words[i],1,0,1);
    }
    pairs(e);
    if(k_stop(e))return;
    int n=e->n;
    for(int i=4;i<n&&!k_stop(e);i++) {
        k_try(e,"ax",i,0,1);
        for(int j=0;j<4;j++){
            k_try(e,"+xy",i,j,1);k_try(e,"-xy",i,j,1);
            k_try(e,"*xy",i,j,1);
        }
        if(e->n>=1350)break;
    }
    pairs(e);
}
