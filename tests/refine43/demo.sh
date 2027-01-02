#!/bin/sh
# Native demonstration. Use the recorded curriculum for the larger fits.
set -eu
r=evidence/refine43
lab=tools/refine43
t=tests/refine43
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-discover.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"

echo '1. 从原始规则表重新求解，学一条判断删除是否安全的规则'
sh "$t/teach.sh" "$d/learned.law" > "$d/lesson"
grep -E '^(reject|fit) ' "$d/lesson"
cmp "$d/learned.law" "$lab/deletion.law"

echo '2. 展会收箱。删除两个未用的查询后，行动方案保持不变'
sh "$lab/build.sh" --law "$d/learned.law" explore "$d/inspect" tests/practice43/confirm/confirm3/model.boy
"$d/inspect" 2 23 reverse < "$r/study/parent.mem" > "$d/before"
grep -x 'pair 100111111 23 15 21' "$d/before"
grep -x 'before 9502 51164' "$d/before"
grep -x 'edited 10122 40978' "$d/before"
echo '前后两行都按方法 15、21 排列。旧经验却会在第二行改用更贵的 21。'
build/goodboy release "$d/rebuild" "$lab/rebuild.boy"
"$d/rebuild" < "$r/study/pairs.txt" > "$d/rebuilt"
cmp "$d/rebuilt" "$r/study/rebuild.mem"
"$d/inspect" 2 23 reverse < "$d/rebuilt" > "$d/after"
grep -x 'pair 000111111 22 15 15' "$d/after"

echo '3. 从记录的 622 组练习重建选择器，再向它寻找反例'
build/goodboy release "$d/fit" "$lab/fit.boy"
"$d/fit" < "$r/probe/pairs.txt" > "$d/paired"
cmp "$d/paired" "$r/probe/paired.mem"
sh "$lab/siblings.sh" "$d/attack" examples/action_ferry.boy
"$d/attack" 10 < "$d/paired" > "$d/ferry"
grep -x 'switch 0 10 0001 1' "$d/ferry"
grep -x 'view 1001 64 32 21 28 13' "$d/ferry"
grep -x 'view 0101 48 0 15 11 33' "$d/ferry"
echo '两个版本都直接走代收点。每行末尾两数依次为所选方法和另一方法的搜索费用。'
echo '4. 用刚找到的反例和其余 86 组记录重学，编译只接收真实回答的计划'
sed -n '/^box /,$p' "$d/ferry" > "$d/live-example"
head -n 6 "$r/renew/new.txt" | cmp - "$d/live-example"
cat "$r/probe/pairs.txt" "$d/live-example" > "$d/enlarged"
tail -n +7 "$r/renew/new.txt" >> "$d/enlarged"
"$d/fit" < "$d/enlarged" > "$d/new"
cmp "$d/new" "$r/renew/new.mem"
"$lab/goodboy" plan --memory "$d/new" "$d/plan.boy" examples/action_ferry.boy -- 9
build/goodboy release "$d/run" "$d/plan.boy"
printf 'rising\n' | "$d/run" > "$d/east"
printf 'falling\n' | "$d/run" > "$d/west"
printf 'ask tide\ndo east\ndone\n' | cmp - "$d/east"
printf 'ask tide\ndo west\ndone\n' | cmp - "$d/west"
cat "$d/east" "$d/west"
echo '以上只演示学习与执行。陌生题上的收益和退步请看 evidence/refine43/README.md。'
