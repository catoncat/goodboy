#!/bin/sh
set -eu
unset GOODBOY_GUIDE GOODBOY_OMIT GOODBOY_PRIOR GOODBOY_BUDGET GOODBOY_POLICY
gb=$1;dir=$2;shift 2
db=evidence/native43/guide/pilot.db
mkdir -p "$dir"
for p in imagine judge; do
    cc -std=c11 -O2 "tests/native43/$p.c" -o "$dir/$p"
done
for guide in "$@";do
    mkdir "$dir/$guide"
    i=0
    while [ "$i" -lt 64 ];do
        i=$((i+1))
        "$dir/imagine" "$db" $((12061+i)) >"$dir/data"
        unset GOODBOY_POLICY GOODBOY_GUIDE
        if [ "$guide" != none ];then export GOODBOY_GUIDE="$guide";fi
        readresult=$("$gb" induce grow "$db" "$dir/$guide/$i.boy" <"$dir/data")
        read -r term attempts distinct cpu active <<END
$readresult
END
        result=none
        if [ "$term" != '?' ];then
            if "$dir/judge" "$term" <"$dir/data" >/dev/null;then result=pass;else result=wrong;fi
        fi
        echo "$i,$guide,$result,$term,$attempts,$distinct,$cpu,$active"
    done
done
