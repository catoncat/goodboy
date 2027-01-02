#!/bin/sh
# Live, offline replay. No Python. Run from the repository root after make kit.
set -eu
export LC_ALL=C
root=$(cd "${1:-.}" && pwd)
tests=$root/tests/invariant43
archive=$root/evidence/invariant43
course=$root/tests/experience43/course.txt
lens=$tests/finalC
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-replay.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
sh "$tests/build.sh" "$root" "$d"
model=$d/model
# The archived numbers below are read only *after* learning, as checks.
"$model" learn < "$course" > "$d/old"
cmp "$d/old" "$archive/memory.txt"
set -- $(awk '$1=="gate" && $2==4 {print $3,$4,$5,$6}' "$d/old")
[ "$#" = 4 ]
prior=$(awk '$1=="choose" {print $2}' "$d/old")
show_rule() {
    awk -v p="$1" -v t="$2" -v x="$3" -v y="$4" 'BEGIN {
        split("states buttons starts targets max_frequency 1",s)
        if(p>=216) exit 1
        printf "  If %s × %s − %s ≤ %d, choose %d. Otherwise choose %d.\n",s[1+int(p/36)],s[1+int(p/6)%6],s[1+p%6],t,x,y
    }'
}
awk '$1=="course" {printf "Training on %d tasks. Only constrained starts count. max_frequency is the largest number of starts requiring the same target.\n",$2}' "$d/old"
show_rule "$@"
sed -n '31p' "$course" > "$d/source"
"$d/rebuild" attack "$1" "$2" < "$d/source" > "$d/twin"
sed -n '31p' "$archive/rebuild/attacks/g4.txt" > "$d/certificate-input"
cmp "$d/twin" "$d/certificate-input"
awk -F, '$1=="g4" && $2==31 && $3=="=" {ok=1; print $5} END {if(!ok) exit 1}' "$archive/rebuild/attacks/proofs.csv" > "$d/want"
cat "$d/source" "$d/twin" > "$d/both"
# Verify the added conditions without a word-length cutoff. No old edge
# can enter the new states. For each new obligation, look for an old one
# implying it on every reachable pair after the same arbitrary sequence.
awk '
    function follows(s,x,goal,    tag,i,j,h,k,u,v,a,b) {
        tag=++stamp
        queue[0]=s*n+x; seen[queue[0]]=tag; h=1
        for(j=0;j<h;j++) {
            k=queue[j]; u=int(k/n); v=k%n
            if(u==want[s] && v!=goal)return 0
            for(i=0;i<m;i++) {
                a=edge[u,i]; b=edge[v,i]; k=a*n+b
                if(seen[k]!=tag){seen[k]=tag;queue[h++]=k}
            }
        }
        return 1
    }
    NR==1{
        N=$1; m=$2
        for(i=0;i<N;i++) {
            want[i]=$(NF-N+1+i)
            for(j=0;j<m;j++) old[i,j]=$(3+j*N+i)
        }
        next
    }
    {
        n=$1
        if(N>=n || $2!=m || NF!=2+n*(m+1))exit 1
        for(i=0;i<n;i++) {
            if(i<N && $(NF-n+1+i)!=(want[i]==N?n:want[i]))exit 1
            for(j=0;j<m;j++){
                edge[i,j]=$(3+j*n+i)
                if(i<N && edge[i,j]!=old[i,j])exit 1
            }
        }
        for(x=N;x<n;x++) {
            goal=$(NF-n+1+x)
            if(goal==n)continue
            added++
            for(s=0;s<N;s++)if(want[s]<N && follows(s,x,goal))break
            if(s==N)exit 1
        }
        if(!added)exit 1
        printf "\nTask 31 adds states (%d) and implied requirements (%d). Every button sequence retains its outcome.\n",n-N,added
    }
    END {if(NR!=2)exit 1}
' "$d/both"
"$model" "$@" 50000 < "$d/both" > "$d/a"
arm=$(awk 'NR==1{print $1}' "$d/a")
"$model" 0 0 "$arm" "$arm" 50000 < "$d/twin" > "$d/b"
"$model" "$@" 16384 < "$d/twin" > "$d/small"
"$model" 0 0 "$arm" "$arm" 16384 < "$d/twin" > "$d/kept"
awk 'FILENAME==ARGV[1]{ans=$1; next}
    FILENAME==ARGV[2] && FNR==1{orig=$1; live=$2; before=$3}
    FILENAME==ARGV[2] && FNR==2{swap=$1; after=$3}
    FILENAME==ARGV[3]{if($1!=orig) exit 1; fixed=$3}
    FILENAME==ARGV[4]{if($2!="?") exit 1; next}
    FILENAME==ARGV[5]{if($1!=orig || $2!=ans) exit 1; ok=1}
    $2!=ans {exit 1}
    END {
        if(!ok || orig==swap) exit 1
        printf "  Answer %s. Method %d took %d lookups before the edit and %d after it. Switching to %d took %d.\n",live,orig,before,fixed,swap,after
        print "  At 16,384 lookups the original method succeeds and the automatic switch exhausts the budget."
    }' "$d/want" "$d/a" "$d/b" "$d/small" "$d/kept"

"$d/rebuild" study "$1" "$2" < "$course" > "$d/new"
cmp "$d/new" "$archive/rebuild/learned.txt"
awk '$1=="forge" {printf "\nAdding implied requirements moves %d tasks across the decision boundary. Retraining uses the measured costs.\n",$7}' "$d/new"
set -- $(awk '$1=="policy" && $2==3 {print $3,$4,$5,$6}' "$d/new")
[ "$#" = 4 ]
show_rule "$@"
"$model" "$@" 50000 < "$d/twin" > "$d/retry"
"$model" "$@" 16384 < "$d/twin" >> "$d/retry"
awk 'NR==FNR {ans=$1; next}
    FNR==1 {if($2!=ans) exit 1; printf "  Edited task 31 returns %s after %d lookups. ",$2,$3}
    FNR==2 {if($2!="?") exit 1; print "The 16,384 limit still binds."}' "$d/want" "$d/retry"

# Replay both alternatives on the same joint dial. Pick the old arm only
# for the counterfactual, never by inspecting a result or an oracle word.
"$model" "$@" 50000 < "$lens/cases.txt" > "$d/separate"
"$model" "$@" 50000 < "$lens/pairs.txt" > "$d/joint"
"$model" 0 0 "$3" "$3" 50000 < "$lens/pairs.txt" > "$d/left"
"$model" 0 0 "$4" "$4" 50000 < "$lens/pairs.txt" > "$d/right"
"$model" 0 0 "$prior" "$prior" 50000 < "$lens/pairs.txt" > "$d/prior"
awk '
    function solved(word,want){if(word=="?")return 0; if(word!=want)exit 1;return 1}
    FILENAME==ARGV[1]{gold[FNR]=$1; n=FNR; next}
    {i=FNR; good=solved($2,gold[i]); lengths[FILENAME]=i}
    FILENAME==ARGV[2]{original+=good; arm[i]=$1}
    FILENAME==ARGV[3] || FILENAME==ARGV[4] {
        if($1==arm[i]) {fixed[i]=good; cost[i]=$3; found[i]=1}
    }
    FILENAME==ARGV[5] {
        if(!found[i])exit 1
        kept+=fixed[i]; chosen+=good
        if($1!=arm[i]) changes++
        if(good && !fixed[i]){
            save++
            if(save==1) example=sprintf("  Task %d exceeds the limit with %d. Switching to %d takes %d lookups and returns %s.",i,arm[i],$1,$3,$2)
        }
        if(!good && fixed[i]) lost++
        if(good && fixed[i] && $3>cost[i] && !pricey) pricey=sprintf("  Both methods solve task %d. Switching increases lookups from %d to %d.",i,cost[i],$3)
    }
    FILENAME==ARGV[6] {old+=good; baseline=$1}
    END {
        for(j=2;j<=6;j++)if(lengths[ARGV[j]]!=n)exit 1
        if(!n || !example || !pricey)exit 1
        printf "\nHeld-out two-axis aperture, %d targets and 50,000 lookups per task.\n",n
        printf "  Separate axes solve %d. With a single dial, retaining the method solves %d and allowing switches solves %d.\n",original,kept,chosen
        printf "  %d switches recover %d tasks and lose %d.\n",changes,save,lost
        print example; print pricey
        printf "  Fixed method %d also solves %d on the combined dial. This comparison isolates the effect of switching.\n",baseline,old
    }' "$lens/answers.txt" "$d/separate" "$d/left" "$d/right" "$d/joint" "$d/prior"
