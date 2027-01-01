// Find combinations of readings that are unchanged when several different
// actions follow the same parent. No action values appear in this system.
// Columns are anonymous measurement channels, not polynomial coefficients.
enum { OC=OB_ARMS+1 };
static int oqmul(OQ a,OQ b,OQ *r) {
    return of_finish(of_abs(a.n)*of_abs(b.n),(of_uint)a.d*b.d,(a.n<0)!=(b.n<0),r);
}
static int oqratio(OQ a,OQ b,OQ *r) {
    return b.n && of_finish(of_abs(a.n)*(of_uint)b.d,(of_uint)a.d*of_abs(b.n),(a.n<0)!=(b.n<0),r);
}
static OQ osignal(const OSnapshot *s,int j) {return j?s->arm[j-1]:s->reading;}
static int omix(const OCoordinate *c,const OSnapshot *s,OQ *out) {
    OQ acc=oint(0);
    for(int j=0;j<OC;j++)if(c->weight[j].n) {
        OQ v;
        if(!oqmul(c->weight[j],osignal(s,j),&v) || v.n==INT64_MIN)return 0;
        v.n=-v.n;if(!oqdiff(acc,v,&acc))return 0;
    }
    *out=acc;return 1;
}
static int obasis(OCoordinate *result) {
    OQ matrix[OB_PAIRS][OC];int height=0;
    for(int i=0;i<OB_PAIRS;i++) {
        int family=i/OB_BRANCH*OB_BRANCH;
        if(i==family)continue;
        for(int j=0;j<OC;j++) {
            OQ a=osignal(&osnap[oedges[i].child],j);
            OQ b=osignal(&osnap[oedges[family].child],j);
            if(!oqdiff(a,b,&matrix[height][j]))return 0;
        }
        height++;
    }
    int rank=0,pivot[OC]={0},fixed[OC]={0};
    for(int j=0;j<OC;j++) {
        int r=rank;
        while(r<height && !matrix[r][j].n)r++;
        if(r==height)continue;
        OQ divisor=matrix[r][j];
        for(int k=0;k<OC;k++) {
            OQ temp=matrix[r][k];matrix[r][k]=matrix[rank][k];
            if(!oqratio(temp,divisor,&matrix[rank][k]))return 0;
        }
        for(int i=0;i<height;i++)if(i!=rank && matrix[i][j].n) {
            OQ factor=matrix[i][j];
            for(int k=0;k<OC;k++) {
                OQ v;
                if(!oqmul(factor,matrix[rank][k],&v) || !oqdiff(matrix[i][k],v,&matrix[i][k]))return 0;
            }
        }
        pivot[rank++]=j;fixed[j]=1;
    }
    int n=0;
    for(int freecol=0;freecol<OC;freecol++)if(!fixed[freecol]) {
        OCoordinate c={.kind=4,.index=n,.pole={0,1}};
        for(int i=0;i<OC;i++)c.weight[i]=oint(i==freecol);
        for(int r=0;r<rank;r++) {
            OQ v=matrix[r][freecol];if(v.n==INT64_MIN)return 0;
            v.n=-v.n;c.weight[pivot[r]]=v;
        }
        OQ first=oint(0);int varying=0;
        for(int i=0;i<OB_POINTS;i++) {
            OQ z;if(!omix(&c,osnap+i,&z))return 0;
            if(!i)first=z;
            if(!osame(z,first))varying=1;
        }
        if(varying && n<OB_ARMS)result[n++]=c;
    }
    fprintf(stderr,"sibling experiments %d x %d, rank %d, %d nonconstant directions\n",height,OC,rank,n);
    return n;
}
