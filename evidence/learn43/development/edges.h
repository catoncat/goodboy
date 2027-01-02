// A first attempt: treat previously proven terms as extra witnesses.
typedef struct { int n; char words[480][24]; unsigned hits[480],edge[128][8]; } Memory;
static const char parent_ops[]="a+-r*mn";
static void update(Memory *m,const char *s,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(;*s;s++){
        int len=k_span(s),i=0;
        if(len<2||len>=24)continue;
        int p=(int)(strchr(parent_ops,s[0])-parent_ops);
        m->edge[(unsigned char)s[1]][p]++;
        if(s[0]!='a'){
            int q=p==2?3:p;
            m->edge[(unsigned char)s[1+k_span(s+1)]][q]++;
        }
        if(len<=4)continue;
        while(i<m->n&&(strncmp(s,m->words[i],len)||m->words[i][len]))i++;
        if(i==m->n&&i<480){
            memcpy(m->words[i],s,len);m->n++;
        }
        if(i<480)m->hits[i]++;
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
static void pairs(KSearch *e,int start) {
    int count=e->n;
    for(int i=start;i<count&&!k_stop(e);i++){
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
            for(int j=0;i>=start&&j<n&&!k_stop(e);j++){
                e->tries++;
                if((masks[j]|mask)==4095)k_try(e,mode?"nxy":"mxy",idx[j],i,1);
            }
            int found=0;
            for(int j=0;j<n;j++)if(masks[j]==mask){found=1;break;}
            if(!found){idx[n]=i;masks[n++]=mask;}
        }
    }
}
static void query(const Memory *m,KSearch *e) {
    basis(e);if(e->done)return;
    int base=e->n;
    for(int i=0;i<m->n&&!k_stop(e);i++){
        k_try(e,m->words[i],0,1,1);
        k_try(e,m->words[i],1,0,1);
    }
    pairs(e,0);
    if(k_stop(e))return;
    int n=e->n;
    const char *op[]={"ax","+xy","-xy","-yx","*xy","mxy","nxy"};
    for(int i=4;i<base&&!k_stop(e);i++) {
        int len=strlen(e->terms[i].expr);
        if(len>3)continue;
        for(int j=0;j<n&&!k_stop(e);j++){
            if(strlen(e->terms[j].expr)>3||j>i)continue;
            for(int k=1;k<=6;k++)k_try(e,op[k],i,j,1);
        }
    }
    for(int i=4;i<base&&!k_stop(e);i++) {
        if(strlen(e->terms[i].expr)<4)continue;
        for(int j=0;j<4;j++)for(int k=1;k<=6;k++) {
            if(!m->edge[(unsigned char)e->terms[i].expr[0]][k]&&k!=1&&k!=2)continue;
            k_try(e,op[k],i,j,1);
        }
        if(e->n>=1230)break;
    }
    int end=e->n;
    for(int i=4;i<end&&!k_stop(e)&&e->n<1590;i++){
        if(m->edge[(unsigned char)e->terms[i].expr[0]][0]||i<n)
            k_try(e,"ax",i,0,1);
    }
    pairs(e,n);
}
