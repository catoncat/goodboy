// A coordinate can be a question about a *future* snapshot. Three siblings
// expose six edge differences. Compare a second fanout there with a second
// fanout here. Fit all three equations on the same directed experiments.
typedef struct { int channel[2], probe[3], flat; } OLag;
static void ol_questions(const OSnapshot *s,const OLag *p,OQ q[2][6]) {
    OSnapshot center=*s,child={0};
    for(int k=0;k<2;k++) {
        OQ values[4]={center.reading};
        int n=0;
        for(int j=0;j<3;j++) {
            OSnapshot reply=oread(&center,p->probe[j]);
            if(!k && !j)child=reply;
            values[j+1]=reply.reading;
            for(int i=0;i<=j;i++)
                if(!oqdiff(reply.reading,values[i],&q[k][n++]))ob_fail("coordinate out of range");
        }
        if(!p->flat)center=child;
    }
}
static void ol_emit(FILE *s,int64_t c[3][20]) {
    fputs("// Arguments: y.num y.den z.num z.den w.num w.den. One action per line.\n",s);
    fputs(strchr(oe_arithmetic,'\n')+1,s);
    for(int i=0;i<3;i++) {
        fprintf(s,"fn lag%d(y: oe_Rat, z: oe_Rat, x: oe_Rat) -> oe_Rat {\n",i);
        oe_polynomial(s,c[i],"top");
        oe_polynomial(s,c[i]+10,"bot");
        fputs("    return oe_div(top, bot);\n}\n\n",s);
    }
    fputs("fn main() {\n"
          "    if argc() != 6u { panic(\"expected three rational coordinates\"); }\n"
          "    var y = oe_ratio(parse(arg(0u)), parse(arg(1u)));\n"
          "    var z = oe_ratio(parse(arg(2u)), parse(arg(3u)));\n"
          "    var w = oe_ratio(parse(arg(4u)), parse(arg(5u)));\n"
          "    while true {\n"
          "        let line = read_line();\n"
          "        if eof() { break; }\n"
          "        let x = oe_Rat(parse(line), 1);\n"
          "        let a = oe_add(y, lag0(z, w, x));\n"
          "        let b = lag1(z, w, x);\n"
          "        let c = lag2(z, w, x);\n"
          "        y.num = a.num; y.den = a.den;\n"
          "        z.num = b.num; z.den = b.den;\n"
          "        w.num = c.num; w.den = c.den;\n"
          "        print(show(y.num) + \" \" + show(y.den) + \" \" + show(z.num) + \" \" + show(z.den) + \" \" + show(w.num) + \" \" + show(w.den));\n"
          "    }\n}\n",s);
}
static int ol_calibrate(FILE *f,int n) {
    OLag p={0};
    if(fscanf(f,"GB-LAG-1 %d %d %d %d %d %d",p.channel,p.channel+1,&p.flat,p.probe,p.probe+1,p.probe+2)!=6)
        return 0;
    for(int i=0;i<3;i++)if(p.probe[i]<-1000 || p.probe[i]>1000 ||
        (i<2 && (unsigned)p.channel[i]>=6))ob_fail("invalid lag plan");
    fclose(f);
    for(int i=0;i<n;i++) {
        OSnapshot s=oread(NULL,0);
        OQ q[2][6];ol_questions(&s,&p,q);
        printf("I %s %" PRId64 " %" PRId64,s.token,s.reading.n,s.reading.d);
        for(int j=0;j<2;j++) {
            OQ z=q[j][p.channel[j]];
            printf(" %" PRId64 " %" PRId64,z.n,z.d);
        }
        putchar('\n');fflush(stdout);
    }
    return 1;
}
static int ol_discover(const char *src,const char *plan,int *probe,int flat) {
    OLag p={.flat=flat};
    memcpy(p.probe,probe,sizeof p.probe);
    OQ q[OB_POINTS][2][6],rows[OB_PAIRS][4];
    int best=INT_MAX, fits=0, explain[3]={0};
    int64_t chosen[3][20];
    for(int i=0;i<OB_POINTS;i++)ol_questions(osnap+i,&p,q[i]);
    for(int a=0;a<6;a++)for(int b=0;b<6;b++) {
        int cost=0,j;
        int64_t c[3][20];
        for(j=0;j<3;j++) {
            for(int i=0;i<OB_PAIRS;i++) {
                OEdge e=oedges[i]; OQ *r=rows[i];
                r[0]=q[e.parent][0][a];r[1]=q[e.parent][1][b];r[2]=oint(e.action);
                if(j)r[3]=q[e.child][j-1][j==1?a:b];
                else if(!oqdiff(osnap[e.child].reading,osnap[e.parent].reading,&r[3]))return 0;
            }
            if(!observer_fit(OB_PAIRS,rows,c[j]))break;
            cost+=ocost(c[j]); ++explain[j];
        }
        if(j<3)continue;
        ++fits;
        if(cost<best) {
            best=cost;p.channel[0]=a;p.channel[1]=b;
            memcpy(chosen,c,sizeof chosen);
        }
    }
    fprintf(stderr,"fanout depth %d, survived %d/%d/%d of 36, %d models\n",
            flat?1:2,explain[0],explain[1],explain[2],fits);
    if(best==INT_MAX)return 0;
    fprintf(stderr,"selected channels %d %d cost %d\n",p.channel[0],p.channel[1],best);
    FILE *s=fopen(src,"wx");if(!s)ob_fail("expected fresh program path");
    ol_emit(s,chosen);
    if(ferror(s) || fclose(s))ob_fail("emission failed");
    FILE *f=fopen(plan,"wx");if(!f)ob_fail("expected fresh plan path");
    fprintf(f,"GB-LAG-1 %d %d %d %d %d %d\n",p.channel[0],p.channel[1],flat,probe[0],probe[1],probe[2]);
    for(int j=0;j<3;j++)for(int i=0;i<20;i++)
        fprintf(f,"%" PRId64 "%c",chosen[j][i],i==19?'\n':' ');
    if(ferror(f) || fclose(f))ob_fail("could not write plan");
    return 1;
}
