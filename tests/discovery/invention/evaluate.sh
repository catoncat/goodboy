#!/bin/sh
set -eu
d=$1
src=tests/discovery/invention
old=tests/discovery/inquiry
lib=stdlib/methods
gb=build/goodboy
"$gb" release "$d/score" "$lib/relation.boy" "$lib/branch.boy" "$d/search.boy" "$src/score.boy" "$old/oracle.boy"
"$gb" release "$d/clock" "$lib/relation.boy" "$lib/branch.boy" "$d/search.boy" "$d/direct.boy" "$src/bench.boy"
shift
echo 'family,arm,optimal,ticks,proof_iterations,cuts,at32,at64,at128' > "$d/summary.csv"
for path in "$@"; do
    f=$(basename "$path" .boy)
    "$gb" release "$d/questions" "$lib/relation.boy" "$old/family.boy" "$path"
    "$d/questions" > "$d/$f.in"
    "$d/score" < "$d/$f.in" > "$d/$f.csv"
    awk -F, -v f="$f" '
        {a=$2; hits[a]+=($3==$4); ticks[a]+=$5; proof[a]+=$6; cuts[a]+=$7
         for(i=8;i<=10;i++) limited[a,i]+=($i==$3)}
        END {
          for(a=0;a<9;a++){
            printf "%s,%d,%d",f,a,hits[a]
            if(a==0){print ",,,,,,";continue}
            printf ",%d,%d,%d",ticks[a],proof[a],cuts[a]
            if(a==1){print ",,,";continue}
            printf ",%d,%d,%d\n",limited[a,8],limited[a,9],limited[a,10]
          }
        }' "$d/$f.csv" >> "$d/summary.csv"
done
cat "$d/summary.csv"
