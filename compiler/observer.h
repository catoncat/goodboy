// Discovery sees only a single scalar reading per opaque snapshot. A handle
// can be sent back to the channel but is never an operand or a model input.
#include "observer_fit.h"
#include "observer_emit.h"

enum { OB_ROOTS=32, OB_BRANCH=4, OB_PAIRS=OB_ROOTS*OB_BRANCH, OB_POINTS=OB_ROOTS+OB_PAIRS, OB_ARMS=6 };
typedef struct { char token[33]; OQ reading,arm[OB_ARMS]; } OSnapshot;
typedef struct { int parent,action,child; } OEdge;
typedef struct { int kind,index,probes[OB_ARMS];OQ pole,weight[OB_ARMS+1]; } OCoordinate;
typedef struct { OCoordinate feature; int cost;int64_t coeff[2][20]; } OModel;
static OSnapshot osnap[OB_POINTS];
static OEdge oedges[OB_PAIRS];
static OQ oint(int64_t n) { return (OQ){n,1}; }
static int osame(OQ a,OQ b) { return a.n==b.n && a.d==b.d; }
static _Noreturn void ob_fail(const char *s) {fprintf(stderr,"discovery: %s\n",s);exit(2);}
static OSnapshot oread(const OSnapshot *s,int x) {
    if(s)printf("A %s %d\n",s->token,x);
    else puts("S");
    fflush(stdout);
    OSnapshot a={0};
    if(scanf("%32s %" SCNd64 " %" SCNd64,a.token,&a.reading.n,&a.reading.d)!=3 ||
       strlen(a.token)!=32 || a.reading.d<1 ||
       of_gcd(of_abs(a.reading.n),(of_uint)a.reading.d)!=1)
        ob_fail("expected a handle and reduced rational");
    return a;
}
static void ocollect(int *probe,int arms) {
    for(int i=0;i<OB_ROOTS;i++)osnap[i]=oread(NULL,0);
    int found=0;
    for(int i=0;i<OB_ROOTS && !found;i++)for(int j=0;j<i;j++) {
        OQ v=osnap[i].reading;
        if(osame(v,osnap[j].reading) && v.d==1 && v.n>=-800 && v.n<=800) {
            probe[0]=(int)v.n;found=1;break;
        }
    }
    // First try feeding an ambiguous reading back to the device. Explore
    // both sides and farther afield. These are experimental inputs only.
    int step=1;
    const char *gap=getenv("GOODBOY_PROBE_GAP");
    if(gap) {
        char *end;long z=strtol(gap,&end,10);
        if(*end || z<1 || z>10)ob_fail("probe gap must be 1..10");
        step=(int)z;
    }
    for(int j=1;j<OB_ARMS;j++) {
        probe[j]=probe[0]+(j&1?step:-step);
        step=step*2+1;
    }
    unsigned rng=739019;
    for(int i=0;i<OB_PAIRS;i++) {
        rng=rng*1664525u+1013904223u;
        int x=i%OB_BRANCH==0 ? probe[1] : (int)(rng%2001)-1000;
        oedges[i]=(OEdge){i/OB_BRANCH,x,OB_ROOTS+i};
        osnap[OB_ROOTS+i]=oread(osnap+i/OB_BRANCH,x);
    }
    if(arms)for(int j=0;j<OB_ARMS;j++)for(int i=0;i<OB_POINTS;i++)
        osnap[i].arm[j]=oread(osnap+i,probe[j]).reading;
}
// Compute a Newton coefficient of the response as a function of the
// experimental action. The coordinate need not itself be a sensor reading.
static int oqdiff(OQ a,OQ b,OQ *r) {
    of_int n=(of_int)a.n*b.d-(of_int)b.n*a.d;
    return of_finish(of_abs(n),(of_uint)a.d*b.d,n<0,r);
}
#include "observer_space.h"
static int ocoord(OCoordinate c,OSnapshot *a,OQ *out) {
    if(!c.kind) { *out=oint(0);return 1; }
    if(c.kind==1) { *out=a->arm[c.index];return 1; }
    if(c.kind>=4) {
        if(!omix(&c,a,out))return 0;
        if(c.kind==4)return 1;
        OQ v;
        if(!oqdiff(*out,c.pole,&v) || !v.n)return 0;
        return of_finish(v.d,of_abs(v.n),v.n<0,out);
    }
    OQ m[OB_ARMS];
    for(int j=0;j<=c.index;j++)m[j]=a->arm[j];
    for(int k=1;k<=c.index;k++)for(int j=c.index;j>=k;j--) {
        int d=c.probes[j]-c.probes[j-k];OQ v;
        if(!d || !oqdiff(m[j],m[j-1],&v) ||
           !of_finish(of_abs(v.n),(of_uint)v.d*of_abs(d),(v.n<0)!=(d<0),&m[j]))return 0;
    }
    *out=m[c.index];
    if(c.kind==3) {
        OQ v;
        if(!oqdiff(*out,c.pole,&v) || !v.n)return 0;
        return of_finish(v.d,of_abs(v.n),v.n<0,out);
    }
    return 1;
}
// Fit a map of the coordinate to its successor, without supplying either
// the event or the current score. If the fitted projective map has a
// repeated finite fixed point, send that point to infinity. In this
// chart its update becomes an affine translation. Refit both equations
// from scratch and score them instead of assuming that this helps.
static int ostraighten(OCoordinate c,OQ *pole) {
    OQ r[OB_PAIRS][4];int64_t v[20];
    for(int i=0;i<OB_PAIRS;i++) {
        OEdge e=oedges[i];r[i][0]=r[i][2]=oint(0);
        if(!ocoord(c,osnap+e.parent,&r[i][1]) ||
           !ocoord(c,osnap+e.child,&r[i][3]))return 0;
    }
    if(!observer_fit(OB_PAIRS,r,v))return 0;
    for(int i=0;i<20;i++)if(v[i] && (i%10!=0 && i%10!=2))return 0;
    if(!v[12])return 0;
    of_int a=v[0],b=v[2],g=v[10],d=v[12];
    if(of_abs(a)>INT32_MAX || of_abs(b)>INT32_MAX ||
       of_abs(g)>INT32_MAX || of_abs(d)>INT32_MAX ||
       b*g==a*d || (b-g)*(b-g)+4*d*a!=0)return 0;
    if(!of_finish(of_abs(b-g),of_abs(2*d),(b<g)!=(d<0),pole))return 0;
    fprintf(stderr,"autonomous map (%" PRId64 " + %" PRId64 " t)/(%" PRId64 " + %" PRId64 " t), repeated fixed point %" PRId64 "/%" PRId64 "\n",
        v[0],v[2],v[10],v[12],pole->n,pole->d);
    return 1;
}
static void oshow(OQ q) {fprintf(stderr,"%" PRId64 "/%" PRId64,q.n,q.d);}
static int owitness(OQ *z) {
    for(int i=0;i<OB_PAIRS;i++)for(int j=0;j<i;j++) {
        OEdge a=oedges[j],b=oedges[i];
        if(a.action==b.action && osame(osnap[a.parent].reading,osnap[b.parent].reading) &&
           osame(z[a.parent],z[b.parent]) && !osame(osnap[a.child].reading,osnap[b.child].reading)) {
            fprintf(stderr,"collision y=");oshow(osnap[a.parent].reading);
            fprintf(stderr," x=%d gives ",a.action);oshow(osnap[a.child].reading);
            fprintf(stderr," or ");oshow(osnap[b.child].reading);fputc('\n',stderr);return 1;
        }
    }
    return 0;
}
static int ocost(const int64_t *c) {
    int score=0;
    for(int i=0;i<20;i++)if(c[i]) {
        if(i==10 && c[i]==1)continue;
        score+=1+(i%10>=4)*2+(i>10)*6;
        for(of_uint n=of_abs(c[i]);n>1;n>>=1)++score;
    }
    return score;
}
static int otry(OCoordinate c,OModel *best) {
    OModel trial={.feature=c}; OQ z[OB_POINTS],rows[OB_PAIRS][4];
    fprintf(stderr,"hypothesis %d.%d ",c.kind,c.index);
    for(int i=0;i<OB_POINTS;i++)if(!ocoord(c,osnap+i,&z[i])) {
        fprintf(stderr,"undefined observation\n");return 0;
    }
    if(owitness(z))return 0;
    for(int j=0;j<2;j++) {
        for(int i=0;i<OB_PAIRS;i++) {
            OEdge e=oedges[i]; OQ *r=rows[i];
            r[0]=osnap[e.parent].reading;r[1]=z[e.parent];r[2]=oint(e.action);
            r[3]=j?z[e.child]:osnap[e.child].reading;
        }
        if(!observer_fit(OB_PAIRS,rows,trial.coeff[j])) {
            fprintf(stderr,"no exact %s update\n",j?"latent":"reading");return 0;
        }
        trial.cost+=ocost(trial.coeff[j]);
    }
    fprintf(stderr,"exact on %d transitions, cost %d\n",OB_PAIRS,trial.cost);
    if(trial.cost<best->cost)*best=trial;
    return 1;
}
static int oneed(OCoordinate c,int j) {
    if(c.kind==0)return 0;
    if(c.kind==1)return j==c.index;
    if(c.kind>=4)return c.weight[j+1].n!=0;
    return j<=c.index;
}
#include "observer_orbit.h"
#include "observer_lag.h"
static int ocalibrate(const char *file,int count) {
    FILE *f=fopen(file,"r");
    if(!f)ob_fail("missing probe plan");
    if(ol_calibrate(f,count))return 0;
    rewind(f);
    OCoordinate c={0};
    if(fscanf(f,"GB-OBS-1 %d %d %" SCNd64 " %" SCNd64,&c.kind,&c.index,&c.pole.n,&c.pole.d)!=4 ||
       c.kind<0 || c.kind>6 || c.index<0 || c.index>=OB_ARMS || c.pole.d<=0)
        ob_fail("invalid probe plan");
    for(int i=0;i<OB_ARMS;i++)
        if(fscanf(f,"%d",&c.probes[i])!=1 || c.probes[i]<-1000 || c.probes[i]>1000)ob_fail("invalid probe");
    if(c.kind==4 || c.kind==5)for(int j=0;j<OC;j++)
        if(fscanf(f,"%" SCNd64 " %" SCNd64,&c.weight[j].n,&c.weight[j].d)!=2 ||
           c.weight[j].d<=0)ob_fail("invalid measurement basis");
    fclose(f);
    for(int i=0;i<count;i++) {
        OSnapshot a=oread(NULL,0); OQ z;
        if(c.kind==6) {
            if(!oorbit(&a,c.probes[0],c.index+1,&z))ob_fail("no stable interval in calibration");
        } else {
            for(int j=0;j<OB_ARMS;j++)
                if(oneed(c,j))a.arm[j]=oread(&a,c.probes[j]).reading;
            if(!ocoord(c,&a,&z))ob_fail("cannot initialize this coordinate");
        }
        printf("I %s %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 "\n",a.token,a.reading.n,a.reading.d,z.n,z.d);
        fflush(stdout);
    }
    return 0;
}
static int odiscover(const char *src,const char *plan) {
    OModel best={.cost=INT_MAX};
    OCoordinate c={.pole={0,1}};
    const char *mode=getenv("GOODBOY_OBSERVATIONS");
    int fallback=!mode;
    if(!mode)mode="auto";
    int orbit=!strcmp(mode,"orbit") || !strcmp(mode,"short") || !strcmp(mode,"orbit-rational");
    int lag=!strcmp(mode,"lag") || !strcmp(mode,"flat");
    ocollect(c.probes,!orbit && !lag);
    if(lag) {
        if(ol_discover(src,plan,c.probes,!strcmp(mode,"flat")))return 0;
        ob_fail("no exact model on these fanouts");
    }
    if(orbit) {
        if(oextrapolate(src,plan,!strcmp(mode,"short")?1:OR_STEPS,
                         c.probes[1]>=0?1000:-1000,!strcmp(mode,"orbit-rational")))return 0;
        ob_fail("no exact orbit model");
    }
    fprintf(stderr,"32 opaque roots; probes");
    for(int i=0;i<OB_ARMS;i++)fprintf(stderr," %d",c.probes[i]);
    fprintf(stderr,"\n");
    if(strcmp(mode,"auto") && strcmp(mode,"reading") && strcmp(mode,"raw") &&
       strcmp(mode,"curve") && strcmp(mode,"space") && strcmp(mode,"linear"))
        ob_fail("unknown observation ablation");
    otry(c,&best);
    if(!strcmp(mode,"space") || !strcmp(mode,"linear") || !strcmp(mode,"auto")) {
        OCoordinate basis[OB_ARMS];
        int size=obasis(basis);
        for(int i=0;i<size;i++) {
            OCoordinate b=basis[i];
            memcpy(b.probes,c.probes,sizeof b.probes);
            fprintf(stderr,"direction");
            for(int j=0;j<OC;j++) {fputc(' ',stderr);oshow(b.weight[j]);}
            fputc('\n',stderr);
            otry(b,&best);
            if(strcmp(mode,"linear") && ostraighten(b,&b.pole)) {
                b.kind=5;otry(b,&best);
            }
        }
    }
    c.kind=1;
    if(!strcmp(mode,"raw") || !strcmp(mode,"auto"))
    for(int i=0;i<OB_ARMS;i++) { c.index=i;otry(c,&best); }
    if(!strcmp(mode,"curve"))for(int i=1;i<OB_ARMS;i++) {
        c.kind=2;c.index=i;c.pole=oint(0);
        otry(c,&best);
        if(ostraighten(c,&c.pole)) {
            c.kind=3;
            otry(c,&best);
        }
    }
    if(fallback && best.cost==INT_MAX && oextrapolate(src,plan,OR_STEPS,c.probes[1]>=0?1000:-1000,0))return 0;
    if(fallback && best.cost==INT_MAX && ol_discover(src,plan,c.probes,0))return 0;
    if(best.cost==INT_MAX)ob_fail("no model on these observations");
    c=best.feature;
    fprintf(stderr,"selected %d.%d cost %d\n",c.kind,c.index,best.cost);
    FILE *s=fopen(src,"wx");if(!s)ob_fail("expected fresh program path");
    if(observer_emit(s,(const int64_t (*)[20])best.coeff) || fclose(s))ob_fail("emission failed");
    FILE *f=fopen(plan,"wx");if(!f)ob_fail("expected fresh plan path");
    fprintf(f,"GB-OBS-1 %d %d %" PRId64 " %" PRId64 "\n",c.kind,c.index,c.pole.n,c.pole.d);
    for(int i=0;i<OB_ARMS;i++)fprintf(f,"%d ",c.probes[i]);
    fprintf(f,"\n");
    if(c.kind==4 || c.kind==5)for(int j=0;j<OC;j++)
        fprintf(f,"%" PRId64 " %" PRId64 "\n",c.weight[j].n,c.weight[j].d);
    for(int j=0;j<2;j++)for(int i=0;i<20;i++)
        fprintf(f,"%" PRId64 "%c",best.coeff[j][i],i==19?'\n':' ');
    if(fclose(f))ob_fail("plan write failed");
    return 0;
}
