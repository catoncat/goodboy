#!/bin/sh
set -eu
unset GOODBOY_BUDGET GOODBOY_GUIDE GOODBOY_OMIT GOODBOY_PRIOR GOODBOY_POLICY
g=$1
gb=${2:-build/goodboy}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
db=$g/memory/100/grow.db
echo 'id,removed,status,prefix,attempts,distinct,cpu_us,active'
for i in 101 102 103 110;do
    { echo -; awk 'NR>1 && $3>=2 && (++n<=24){print $5}' "$db"; } | while read -r label;do
        out=$tmp/$i.boy
        rm -f "$out"
        s=$(GOODBOY_OMIT="$label" "$gb" induce grow "$db" "$out" < "$g/cases/$i.sample")
        read -r t tries n cpu active <<END
$s
END
        result=none
        if [ "$t" != '?' ]; then
            if "$g/bin/judge" "$t" <"$g/cases/$i.txt" >/dev/null;then result=pass;else result=wrong;fi
        fi
        echo "$i,$label,$result,$t,$tries,$n,$cpu,$active"
    done
done
