// Finite contract for a deterministic, total two-integer observation.
// The driver builds the reference once and reads its public observations.
// Search sees just 12 rows at a time. No formula or reference AST is shared.
static int xt_radius(const char *s) {
    char *tail;long r=strtol(s,&tail,10);
    if(*tail||r<3||r>32)ob_fail("expected radius 3..32");
    return (int)r;
}
static int xt_axis(int i){return i&1?-(i+1)/2:i/2;}
static int xt_grid(int r) {
    for(int j=0;j<=2*r;j++)for(int i=0;i<=2*r;i++)
        printf("%d\n%d\n",xt_axis(i),xt_axis(j));
    return fflush(stdout)!=0;
}
static int xt_read_row(FILE *f,int64_t *v) {
    char buf[64],*t;
    if(!fgets(buf,sizeof buf,f))return 0;
    errno=0;intmax_t x=strtoimax(buf,&t,10);
    if(errno||t==buf||*t!='\n'||t[1]||x<INT64_MIN||x>INT64_MAX)return 0;
    *v=x;return 1;
}
static int xt_train(int r,const char *truth,const char *prior) {
    int w=2*r+1;
    FILE *f=fopen(truth,"r");
    if(!f)ob_fail("missing reference observations");
    int64_t a[65*65];
    for(int k=0;k<w*w;k++)if(!xt_read_row(f,a+k))ob_fail("expected one signed integer per pair");
    if(fgetc(f)!=EOF || ferror(f) || fclose(f))ob_fail("trailing reference output");
    // First expose the origin, the axes, both diagonals and different
    // magnitudes in every quadrant. Then displace the oldest probe by
    // each counterexample. Take the least-radius witness on a tie.
    int p[KEX]={0,2*r,2*r*w,1+w,2+w,1+2*w,2+2*w,2*r+w,2*r*w+1,
                (2*r-1)*w+r,r*w+2*r-1,(2*r-2)*w+2*r};
    f=fopen(prior,"r");if(!f)ob_fail("missing replay");
    int n=0;char body[KLEN];
    while(fscanf(f,"%95s",body)==1) {
        k_valid(body);
        int best=-1,distance=INT_MAX;
        for(int k=0;k<w*w;k++) {
            int x=xt_axis(k%w),y=xt_axis(k/w),ok=1;
            int64_t predicted=k_eval(body,x,y,&ok);
            if(ok && predicted==a[k])continue;
            int d=abs(x)+abs(y);
            if(d<distance){best=k;distance=d;}
        }
        if(best<0) {
            fprintf(stderr,"checked %d points on [-%d,%d]^2\n",w*w,r,r);
            fclose(f);return 0;
        }
        if(n>=KEX)ob_fail("too many refinements");
        if(n==0)fprintf(stderr,"counterexample at (%d,%d)\n",xt_axis(best%w),xt_axis(best/w));
        p[KEX-1-n++]=best;
    }
    if(ferror(f)||fclose(f))ob_fail("replay read failure");
    for(int i=0;i<KEX;i++)
        printf("%d %d %" PRId64 "\n",xt_axis(p[i]%w),xt_axis(p[i]/w),a[p[i]]);
    return fflush(stdout)!=0;
}
static int xt_render(const char *body,int r) {
    k_valid(body);
    printf("// Exact only inside the independently checked square [-%d, %d]^2.\n",r,r);
    fputs("fn gbMag(x: int) -> int { if x < 0 { return -x; } return x; }\n"
          "fn gbMax(x: int, y: int) -> int { if x > y { return x; } return y; }\n"
          "fn gbMin(x: int, y: int) -> int { if x < y { return x; } return y; }\n",stdout);
    printf("fn predict(x: int, y: int) -> int {\n"
           "    if x < -%d || x > %d || y < -%d || y > %d { panic(\"outside checked domain\"); }\n"
           "    return ",r,r,r,r);
    KBook b={0};KCode code={.book=&b,.f=stdout};
    k_render(&code,body,INT_MAX);
    fputs(";\n}\nfn main() {\n    while true {\n"
          "        let a = read_line();\n        if eof() { break; }\n"
          "        let b = read_line();\n        if eof() { panic(\"missing y\"); }\n"
          "        print(show(predict(parse(a), parse(b))));\n    }\n}\n",stdout);
    return fflush(stdout)!=0;
}

// A reading z fixes a slab dz <= ax+by+c <= dz+d-1. Differences
// between opposite edges bound the slopes, without guessing an origin.
// The small denominator and magnitude limits keep every product in int64.
static int64_t xt_floor(int64_t x,int64_t d) {
    return x/d-(x%d<0);
}
static int xt_band(int r) {
    int w=2*r+1;int64_t z[65*65];
    for(int i=0;i<w*w;i++) {
        if(!xt_read_row(stdin,z+i))ob_fail("missing grid value");
        if(z[i]<-(INT64_C(1)<<40) || z[i]>(INT64_C(1)<<40))return 2;
    }
    int64_t dx=z[w-1]-z[w-2],dy=z[w*(w-1)]-z[w*(w-2)];
    for(int d=1;d<=32;d++) {
        int64_t a0=-xt_floor(-dx*d+d-1,2*r),a1=xt_floor(dx*d+d-1,2*r);
        int64_t b0=-xt_floor(-dy*d+d-1,2*r),b1=xt_floor(dy*d+d-1,2*r);
        for(int64_t a=a0;a<=a1;a++)for(int64_t b=b0;b<=b1;b++) {
            int64_t lo=z[0]*d,hi=lo+d-1;
            for(int k=1;k<w*w && lo<=hi;k++) {
                int64_t q=d*z[k]-a*xt_axis(k%w)-b*xt_axis(k/w);
                if(lo<q)lo=q;
                if(hi>q+d-1)hi=q+d-1;
            }
            if(lo>hi)continue;
            int64_t c=lo>0?lo:hi<0?hi:0;
            fprintf(stderr,"band %" PRId64 " %" PRId64 " %" PRId64 " %d, checked %d points\n",
                    a,b,c,d,w*w);
            printf("// All %d integer pairs of the bounded contract were checked.\n"
                   "fn predict(x: int, y: int) -> int {\n"
                   "    if x < -%d || x > %d || y < -%d || y > %d { panic(\"outside checked domain\"); }\n"
                   "    let h = (%" PRId64 ") * x + (%" PRId64 ") * y + (%" PRId64 ");\n"
                   "    if h < 0 { return (h - %d) / %d; }\n"
                   "    return h / %d;\n}\n"
                   "fn main() {\n    while true {\n"
                   "        let a = read_line();\n        if eof() { break; }\n"
                   "        let b = read_line();\n        if eof() { panic(\"missing y\"); }\n"
                   "        print(show(predict(parse(a), parse(b))));\n    }\n}\n",
                   w*w,r,r,r,r,a,b,c,d-1,d,d);
            return fflush(stdout)!=0;
        }
    }
    return 2;
}
