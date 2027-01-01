// If single-step experiments cannot uncover a usable coordinate, drive a
// snapshot repeatedly and extrapolate the stabilized part of the response.
// Retain the intercept, not the probed state. Only exact integer plateaus
// of first differences are supported here.
enum { OR_STEPS=6, OR_PARTS=12 };
#define OR_LIMIT INT64_C(1000000000000)
typedef struct { int64_t bias; int y,z,x; } OFace;
typedef struct { int sign,n; OFace piece[OR_PARTS]; } OEnvelope;
static int64_t odot(OFace a,int64_t *v) {
    return a.bias+a.y*v[0]+a.z*v[1]+a.x*v[2];
}
static int oorbit(OSnapshot *s,int action,int depth,OQ *z) {
    OSnapshot current=*s;
    int64_t delta=0,prior=0;
    if(s->reading.d!=1 || of_abs(s->reading.n)>OR_LIMIT)return 0;
    for(int j=0;j<depth;j++) {
        OSnapshot next=oread(&current,action);
        if(next.reading.d!=1 || of_abs(next.reading.n)>OR_LIMIT)return 0;
        prior=delta;delta=next.reading.n-current.reading.n;
        current=next;
    }
    if(depth>1 && (!delta || prior!=delta))return 0;
    *z=oint(current.reading.n-(depth==1?0:depth*delta));
    return of_abs(z->n)<=OR_LIMIT;
}
static int ocovers(int64_t v[][5],int col,int sign,int radius,OEnvelope *out) {
    // For a fixed normal the largest legal offset is forced by the data.
    // Search the normals and cover equality witnesses, then recheck all rows.
    OFace candidate[343];int n=0;
    for(int a=-radius;a<=radius;a++)for(int b=-radius;b<=radius;b++)for(int c=-radius;c<=radius;c++) {
        OFace t={0,a,b,c};int64_t bound=INT64_MAX;
        for(int i=0;i<OB_PAIRS;i++) {
            int64_t r=sign*v[i][col]-odot(t,v[i]);
            if(r<bound)bound=r;
        }
        t.bias=bound;candidate[n++]=t;
    }
    *out=(OEnvelope){.sign=sign};
    int matched[OB_PAIRS]={0},left=OB_PAIRS;
    while(left && out->n<OR_PARTS) {
        int chosen=-1,most=0,penalty=INT_MAX;
        for(int j=0;j<n;j++) {
            OFace t=candidate[j];int hits=0;
            int cost=abs(t.x)+abs(t.z)+abs(t.y)+(t.bias!=0);
            for(int i=0;i<OB_PAIRS;i++)
                hits+=(!matched[i] && odot(t,v[i])==sign*v[i][col]);
            if(hits>most || (hits==most && cost<penalty)) {
                most=hits;penalty=cost;chosen=j;
            }
        }
        if(!most)return 0;
        OFace t=candidate[chosen];out->piece[out->n++]=t;
        for(int i=0;i<OB_PAIRS;i++)if(!matched[i] && odot(t,v[i])==sign*v[i][col]) {
            matched[i]=1;left--;
        }
    }
    if(left)return 0;
    for(int i=0;i<OB_PAIRS;i++) {
        int64_t y=INT64_MIN;
        for(int j=0;j<out->n;j++) {
            int64_t x=odot(out->piece[j],v[i]);if(x>y)y=x;
        }
        if(sign*y!=v[i][col])return 0;
    }
    return 1;
}
static void oemit_env(FILE *s,OEnvelope a,const char *name) {
    for(int j=0;j<a.n;j++) {
        OFace t=a.piece[j];
        fprintf(s,"        let %s%d = %" PRId64 " + (%d)*y + (%d)*z + (%d)*x;\n",name,j,t.bias,t.y,t.z,t.x);
    }
    fprintf(s,"        var %s = %s0;\n",name,name);
    for(int j=1;j<a.n;j++)fprintf(s,"        if %s%d > %s { %s = %s%d; }\n",name,j,name,name,name,j);
    if(a.sign<0)fprintf(s,"        %s = -%s;\n",name,name);
}
static int oextrapolate(const char *source,const char *plan,int depth,int action,int rational) {
    OQ z[OB_POINTS];int64_t rows[OB_PAIRS][5];
    fprintf(stderr,"explore one repeated action %d at depth %d\n",action,depth);
    for(int i=0;i<OB_POINTS;i++)if(!oorbit(&osnap[i],action,depth,z+i)) {
        fprintf(stderr,"no stable integer interval at point %d\n",i);return 0;
    }
    if(owitness(z))return 0;
    OEnvelope model[2];
    for(int i=0;i<OB_PAIRS;i++) {
        OEdge e=oedges[i];
        rows[i][0]=osnap[e.parent].reading.n;rows[i][1]=z[e.parent].n;rows[i][2]=e.action;
        rows[i][3]=osnap[e.child].reading.n;rows[i][4]=z[e.child].n;
    }
    int64_t coefficients[2][20];
    for(int k=0;k<2;k++) {
        if(rational) {
            OQ q[OB_PAIRS][4];
            for(int i=0;i<OB_PAIRS;i++)for(int j=0;j<4;j++)
                q[i][j]=oint(rows[i][j+(j==3?k:0)]);
            if(!observer_fit(OB_PAIRS,q,coefficients[k]))return 0;
        } else {
            int ok=0;
            for(int radius=1;radius<=3 && !ok;radius++)
                ok=ocovers(rows,k+3,1,radius,&model[k]) || ocovers(rows,k+3,-1,radius,&model[k]);
            if(!ok)return 0;
            fprintf(stderr,"update %d: %d supporting planes, orientation %d\n",k,model[k].n,model[k].sign);
        }
    }
    FILE *s=fopen(source,"wx");if(!s)ob_fail("expected fresh output");
    if(rational) {
        if(observer_emit(s,(const int64_t (*)[20])coefficients))ob_fail("emission failed");
    } else {
        fputs("fn bounded(v: int) -> int {\n"
              "    if v > 1000000000000 || v < -1000000000000 { panic(\"prediction domain\"); }\n"
              "    return v;\n}\nfn main() {\n"
              "    if parse(arg(1u)) != 1 || parse(arg(3u)) != 1 { panic(\"need integers\"); }\n"
              "    var y = bounded(parse(arg(0u)));\n"
              "    var z = bounded(parse(arg(2u)));\n"
              "    while true {\n        let line = read_line();\n        if eof() { break; }\n"
              "        let x = bounded(parse(line));\n",s);
        oemit_env(s,model[0],"ny");oemit_env(s,model[1],"nz");
        fputs("        y = bounded(ny);\n        z = bounded(nz);\n"
              "        print(show(y) + \" 1 \" + show(z) + \" 1\");\n    }\n}\n",s);
    }
    if(fclose(s))ob_fail("emission failed");
    FILE *f=fopen(plan,"wx");if(!f)ob_fail("expected fresh plan");
    fprintf(f,"GB-OBS-1 6 %d 0 1\n%d 0 0 0 0 0\n",depth-1,action);
    if(fclose(f))ob_fail("unable to write plan");
    return 1;
}
