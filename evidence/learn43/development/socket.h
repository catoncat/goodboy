// Retain maps from a free expression and the two inputs to a new column.
typedef struct { char pattern[17]; unsigned short hits,age; } Shape;
typedef struct { Shape s[1050]; int n,era; } Memory;
static void remember(Memory *m,const char *pat){
    int i=0;while(i<m->n&&strcmp(m->s[i].pattern,pat))i++;
    if(i==m->n){
        if(i==1050)return;
        strcpy(m->s[i].pattern,pat);m->n++;
    }
    if(m->s[i].age!=m->era){m->s[i].hits++;m->s[i].age=m->era;}
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;if(!pass)return;
    ++m->era;
    for(const char *s=term;*s;s++){
        int len=k_span(s);
        if(len<3||len>16)continue;
        char a[17];memcpy(a,s,len);a[len]=0;
        if(len>4)remember(m,a);
        for(int j=1;j<len;j++) {
            int k=k_span(s+j);
            if(len-k<2||len-k>6||k<2)continue;
            memcpy(a,s,j);a[j]='?';memcpy(a+j+1,s+j+k,len-j-k);
            a[len-k+1]=0;remember(m,a);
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
    pairs(e,0);if(k_stop(e))return;
    for(int i=0;i<m->n&&!k_stop(e);i++){
        const char *s=m->s[i].pattern;
        if(strchr(s,'?'))continue;
        k_try(e,s,0,1,1);k_try(e,s,1,0,1);
    }
    int prior=e->n;
    for(int i=4;i<base&&!k_stop(e);i++) {
        if(strlen(e->terms[i].expr)>3)continue;
        k_try(e,"ax",i,0,1);
        for(int j=4;j<=i;j++){
            if(strlen(e->terms[j].expr)>3)continue;
            k_try(e,"+xy",i,j,1);k_try(e,"-xy",i,j,1);k_try(e,"-yx",i,j,1);
            k_try(e,"*xy",i,j,1);k_try(e,"mxy",i,j,1);k_try(e,"nxy",i,j,1);
        }
    }
    int a=e->n;
    for(int t=0;t<2&&!k_stop(e);t++){
        for(int i=0;i<m->n&&!k_stop(e)&&e->n<a+550;i++){
            const char *s=m->s[i].pattern,*p=strchr(s,'?');
            if(!p || ((m->s[i].hits>1)!=(t==0)))continue;
            int pre=(int)(p-s);
            for(int j=0;j<base&&!k_stop(e);j++){
                int len=strlen(e->terms[j].expr);if(len>3||len+strlen(s)<7)continue;
                char word[48];memcpy(word,s,pre);strcpy(word+pre,e->terms[j].expr);strcpy(word+pre+len,p+1);
                k_try(e,word,0,1,1);k_try(e,word,1,0,1);
            }
        }
    }
    for(int i=base;i<prior&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
    pairs(e,base);
    if(k_stop(e))return;
    int before=e->n;
    for(int i=4;i<base&&!k_stop(e)&&e->n<1680;i++) {
        if(strlen(e->terms[i].expr)<4)continue;
        for(int j=0;j<4;j++){
            k_try(e,"+xy",i,j,1);k_try(e,"-xy",i,j,1);k_try(e,"*xy",i,j,1);
        }
    }
    pairs(e,before);
}
