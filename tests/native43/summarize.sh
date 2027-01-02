#!/bin/sh
# Verify the frozen observer run, using only its de-identified text tables.
set -eu
if [ "$#" -ne 1 ]; then echo "usage: $0 OBSERVATIONS" >&2; exit 2; fi
export LC_ALL=C
awk -v root="$1" '
function check(ok, message) {
    if (!ok) {
        print group "/" file " line " line ": " message > "/dev/stderr"
        exit 1
    }
}
function openfile(name) { file=name; path=root "/" group "/" file; line=0 }
function row(    s,r) {
    r=(getline s < path)
    check(r>=0, "cannot read")
    if (!r) { close(path); return 0 }
    line++
    sub(/[[:space:]]+$/, "", s)
    $0=s
    return 1
}
function absval(n) { return n<0 ? -n : n }
function integer(x,limit) { return x ~ /^-?[0-9]+$/ && absval(x)<=limit }
function gcd(a,b,    t) { a=absval(a); while(b){ t=a%b; a=b; b=t }; return a }
function trace(    j,delta,best,choice,refused,exit2) {
    FS=" "; openfile("trace")
    check(row() && NF==10 && /^32 opaque roots; probes /, "expected 32 roots and six actions")
    gap=group=="gap" ? 7 : 1
    delta=gap
    for(j=0;j<6;j++) {
        arm[j]=$(5+j)
        check(integer(arm[j],1000), "bad probe")
        if(j) {
            check(arm[j]==arm[0]+(j%2 ? delta : -delta), "inconsistent probe spacing")
            delta=delta*2+1
        }
    }
    tried=exact=collision=latent=reading=0
    rank=dirs="-"; chosen="-"; cost=0; witness=""
    while (row()) {
        if ($1=="sibling") {
            check($3==96 && $5=="7,", "unexpected sibling matrix")
            rank=$7+0; dirs=$8
        }
        if ($1=="hypothesis") {
            tried++
            if ($3=="exact") {
                check($5==128 && $7=="cost" && integer($8,10000), "unexpected fit")
                exact++
                if (!best || $8+0<best) { best=$8+0; choice=$2 }
            } else if ($3=="collision") {
                if (!collision++) witness=substr($0, index($0,"y="))
            } else if ($5=="latent") latent++
            else if ($5=="reading") reading++
            else check(0, "unrecognized hypothesis")
        }
        if ($1=="selected") { chosen=$2; cost=$4+0 }
        if ($0=="discovery: no model on these observations") refused=1
        if ($0=="channel: compiler 0 exited with status 2") exit2=1
    }
    success=(group!="sliding" && group!="unseen" && group!="ablate-reading")
    check(collision && (success ? exact && choice==chosen && best==cost && !refused : !exact && chosen=="-" && refused && exit2), "inconsistent selection")
    if (group=="sliding") check(latent==12, "missing latent rejections")
    if (group=="unseen") check(reading==8, "missing reading rejections")
    printf "%s probes=%s,%s,%s,%s,%s,%s rank=%s directions=%s exact=%d/%d collision=%d no_y=%d no_z=%d", group,arm[0],arm[1],arm[2],arm[3],arm[4],arm[5],rank,dirs,exact,tried,collision,reading,latent
    if (success) printf " selected=%s cost=%d\n",chosen,cost
    else printf " refused=2\n"
    print "  first collision: " witness
}
function plan(    j,i,k,v,score) {
    FS=" "; openfile("plan")
    check(row() && $1=="GB-OBS-1" && $2 "." $3==chosen && $4==0 && $5==1, "plan disagrees with trace")
    kind=$2; probe=$3
    check((kind==1 && probe==1 && arm[1]==84) || (kind==3 && probe==1) ||
          ((kind==4 || kind==5) && probe==0), "unrecognized coordinate")
    calibration=(kind==1 ? 32 : 64)
    check(row() && NF==6, "missing plan probes")
    for (j=0;j<6;j++) check($(j+1)==arm[j], "trace/plan probe mismatch")
    if (kind>=4) for(j=0;j<7;j++)
        check(row() && NF==2 && $1==((j==1)?-1:(j==2)) && $2==1, "unexpected invariant direction")
    for(k=0;k<2;k++) {
        check(row() && NF==20, "expected two 20-term maps")
        for(i=0;i<20;i++) {
            v=$(i+1)
            check(integer(v,100) && (!v || (i%10!=4 && i%10!=7 && i%10!=9)), "outside frozen polynomial bounds")
            coeff[k,i]=v+0
            if (!v || (i==10 && v==1)) continue
            score+=1+2*(i%10>=4)+6*(i>10)
            for(v=absval(v);v>1;v=int(v/2)) score++
        }
    }
    check(!row() && score==cost, "formula cost mismatch")
    if (kind==1) {
        features(84,1,84,1,0)
        check(!poly(0,10) && !poly(1,10), "raw denominator witness lost")
        print "  raw y=z=84/1 x=0: both denominators zero"
    }
}
# Each retained monomial uses a common denominator yd*zd. With |num|<=200000,
# den<=10000, |x|<=1000 and |coeff|<=100 the sums are below 2^53.
function features(yn,yd,zn,zd,x) {
    f[0]=yd*zd; f[1]=yn*zd; f[2]=zn*yd; f[3]=x*f[0]
    f[5]=yn*zn; f[6]=f[1]*x; f[8]=f[2]*x
}
function poly(k,start,    i,s) {
    for(i=0;i<10;i++) s+=coeff[k,start+i]*f[i]
    return s
}
# A reduced result n/d must divide the two integer polynomial values
# by the same factor. This avoids large floating-point cross-products.
function matches(k,n,d,    a,b) {
    a=poly(k,0); b=poly(k,10)
    return b!=0 && (n==0 ? a==0 : (a%n==0 && b%d==0 && a/n==b/d))
}
function resources(blind,    j,role,p,steps,a,i,s,tot,wall,peak,programs,seen,st) {
    FS=","; openfile(blind ? "blind-cost.csv" : "train-cost.csv")
    check(row() && $0=="role,index,s,a,i,steps,cpu_us,wall_us,rss_bytes,status", "bad resources header")
    while(row()) {
        check(NF==10, "bad resources row")
        for (j=2;j<=10;j++) check(integer($j,1e12) && $j>=0, "bad resource value")
        role=$1; p=role=="program"
        check((p && blind && $2==++programs) || (!p && !$2 && (role=="compiler" || role=="oracle" || role=="bridge") && !seen[role]++), "bad role/index")
        s=p?0:32
        a=p?0:(blind?calibration+2048*(role=="oracle"):1088)
        i=(blind && !p && role!="oracle")?32:0
        steps=p?64:(blind && role!="compiler")?2048:0
        st=success?0:2
        check($3==s && $4==a && $5==i && $6==steps && $10==st, "bad query budget or exit")
        if (!p) printf "  %s %s S/A/I/steps=%d/%d/%d/%d cpu_us=%d wall_us=%d rss_bytes=%d status=%d\n",(blind?"blind":"train"),role,s,a,i,steps,$7,$8,$9,st
        else { tot+=$7; wall+=$8; if ($9>peak) peak=$9 }
    }
    check(seen["compiler"] && (success ? seen["oracle"] && seen["bridge"] : line==2), "missing resource records")
    if (blind) {
        check(programs==32, "expected 32 prediction processes")
        printf "  blind programs=%d cpu_us_sum=%d wall_us_sum=%d max_rss_bytes=%d\n",programs,tot,wall,peak
    }
}
function verify(    j,n,step,x,yn,yd,zn,zd,sum,oldsum,oldn,roots,pred,ini_min,ini_max,lastmax,xmin,xmax,fracz,fracy,seq,diff,scale,y_prev,d_prev,z_prev,e_prev,id,seen) {
    FS=","; openfile("blind.csv")
    check(row() && $0=="token,step,input,ref_token,pred_rn,pred_rd,true_rn,true_rd,pred_zn,pred_zd,count,ok", "bad predictions header")
    xmin=1001; xmax=-1001; ini_min=10001
    while(row()) {
        step=(line-2)%65
        check(NF==12 && $2==step && integer($2,64) && $12==1, "bad step or status")
        for(j=5;j<=11;j++) check(integer($j,j%2 && j!=11 ? 200000 : 10000), "outside integer bounds")
        yn=$5+0; yd=$6+0; zn=$9+0; zd=$10+0; n=$11+0
        check(yd>0 && zd>0 && n>0 && gcd(yn,yd)==1 && gcd(zn,zd)==1, "unreduced rational")
        check(yn==$7 && yd==$8 && n%yd==0, "reading mismatch or nonintegral sum")
        sum=(n/yd)*yn
        if (!step) {
            check($3=="", "initial input must be empty")
            id="root" $1
            check(length($1)>0 && !seen[id]++, "missing or duplicate starting point")
            roots++
            if (n<ini_min) ini_min=n
            if (n>ini_max) ini_max=n
        } else {
            check(("root" $1)==id, "starting point changed mid-trajectory")
            check(integer($3,1000) && n==oldn+1, "bad action or count increment")
            x=$3+0
            check(sum==oldsum+x, "mean recurrence mismatch")
            features(y_prev,d_prev,z_prev,e_prev,x)
            check(matches(0,yn,yd) && matches(1,zn,zd), "plan fails on this transition")
            if(x<xmin) xmin=x
            if(x>xmax) xmax=x
            pred++
        }
        if (kind==1) {
            check(zn*yd!=yn*zd && zn*(n+1)==(sum+arm[probe])*zd, "raw count mismatch or singularity")
        } else {
            scale=(kind==3 ? 1 : gap)
            check(kind==4 ? zn*(n+1)==zd*scale : zn*scale==zd*(n+1), "coordinate/count mismatch")
        }
        fracy+=(yd!=1); fracz+=(zd!=1)
        if (n>lastmax) lastmax=n
        seq=$2 "," $3 "," $7 "," $8 "," $11
        if (group=="stock") reference[line]=seq
        else if (reference[line]!=seq) diff++
        oldn=n; oldsum=sum
        # The next input is not available until the following record.
        y_prev=yn; d_prev=yd; z_prev=zn; e_prev=zd
    }
    check(roots==32 && pred==2048 && (!!diff==(group=="repeat")), "unexpected size or blind dataset")
    printf "  blind initial=%d/32 future=%d/2048 coordinate=%d/2080 initial_n=%d..%d all_n=%d..%d input=%d..%d noninteger_y=%d noninteger_z=%d dataset=%s\n",roots,pred,roots+pred,ini_min,ini_max,ini_min,lastmax,xmin,xmax,fracy,fracz,(group=="repeat"?"repeat":"stock")
}
BEGIN {
    nset=split("stock repeat gap ablate-reading ablate-raw ablate-linear ablate-space ablate-curve sliding unseen",groups," ")
    for (g=1;g<=nset;g++) {
        group=groups[g]
        trace()
        resources(0)
        if (success) { plan(); verify(); resources(1) }
    }
}
' </dev/null
