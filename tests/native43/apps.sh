#!/bin/sh
set -eu
out=$1
case "$2" in first|second) bank=$2;; *) exit 2;; esac
shift 2
test ! -e "$out"
mkdir -p "$out"
gb=$PWD/build/goodboy
app=$PWD/tests/native43/apps/$bank.boy
count=$(cat "tests/native43/apps/$bank.count")
unset GOODBOY_LIBRARY GOODBOY_GUIDE GOODBOY_SEARCH GOODBOY_PRIOR GOODBOY_POLICY GOODBOY_BUDGET GOODBOY_OMIT
echo 'strategy,function,status,guesses,expr' > "$out/results.csv"
for src in "$@";do
    if [ "$src" = native ];then
        label=native
        unset GOODBOY_SEARCH
    else
        label=$(basename "$(dirname "$src")")
        export GOODBOY_SEARCH="$out/$label.exe"
        case "$src" in
            *.c) cc -std=c11 -O3 "$src" -lm -o "$GOODBOY_SEARCH";;
            *.cpp) c++ -std=c++17 -O3 "$src" -lm -o "$GOODBOY_SEARCH";;
        esac
    fi
    i=1
    while [ "$i" -le "$count" ];do
        log=$out/$label-$i.log
        if "$gb" derive "$out/$label-$i.boy" 28 "$i" "$app" 2>"$log";then
            status=pass
            grep -q 'checked 3249 points' "$log"
        else
            status=$?
            if [ "$status" != 2 ] || ! grep -q 'no verified expression' "$log";then
                cat "$log" >&2
                exit 1
            fi
            status=none
        fi
        awk -v k="$i" -v s="$label" -v result="$status" 'BEGIN{FS=", ";OFS=","}/^round /{n++;t=$2}/^band /{t=$1}END{print s,k,result,n,t}' "$log" >> "$out/results.csv"
        i=$((i+1))
    done
done
cat "$out/results.csv"
