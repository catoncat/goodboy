#!/bin/sh
# Run every top proposal, then compare with the unedited host and a direct recount.
set -eu
gb=${1:-build/goodboy}
case $gb in /*) ;; *) gb="$PWD/$gb" ;; esac
cd "$(dirname "$0")"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-groups.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
e=../../../examples
"$gb" build "$tmp/groups" "$e/groups.boy"
sed 's/    propose(rules,/    recount(rules,/' "$e/groups.boy" > "$tmp/slow.boy"
"$gb" build "$tmp/recount" "$tmp/slow.boy" recount.boy
"$gb" build "$tmp/world" "$e/delta.boy" trial.boy
"$gb" build "$tmp/control" "$e/delta.boy" delta.boy
fit() { "$tmp/groups" a b c d e f; }
start=1000010000100001000010000100001000010000
"$tmp/world" "$start" > "$tmp/base"
"$tmp/control" "$start" > "$tmp/reference"
cmp "$tmp/base" "$tmp/reference"
{ cat "$tmp/base"; echo '!'; } > "$tmp/start"
cmp "$tmp/start" opening.in
fit < "$tmp/start" > "$tmp/plan"
"$tmp/recount" a b c d e f < "$tmp/start" > "$tmp/check"
cmp "$tmp/plan" "$tmp/check"
cat "$tmp/plan"
grep '^try ' "$tmp/plan" > "$tmp/jobs"
# Run every proposal from the same opening. No experiment is chosen here.
cp "$tmp/base" "$tmp/train"
while read -r op c src dst score mask; do
    "$tmp/world" "$start" "$c" "$src" "$dst" > "$tmp/run$c"
    awk -v c="$c" -v a="$src" -v b="$dst" -v m="$mask" '
        NR==FNR { base[NR]=$0; next }
        FNR<=6 {
            for(i=1;i<=length($0);i++) {
                j=i
                if(FNR==c+1 && i==a+1) j=b+1
                if(FNR==c+1 && i==b+1) j=a+1
                if(substr($0,i,1)!=substr(base[FNR],j,1)) exit 1
            }
        }
        FNR==7 {
            printf "column %d watched",c
            for(i=1;i<=length(m);i++) if(substr(m,i,1)=="1") {
                if(i==a+1 || i==b+1 || substr(base[7],i,1)!="0") exit 1
                printf " %d=%s",i-1,substr($0,i,1)
            }
            print ""
        }
    ' "$tmp/base" "$tmp/run$c" >> "$tmp/outcomes"
    cat "$tmp/run$c" >> "$tmp/train"
done < "$tmp/jobs"
cat "$tmp/outcomes"
diff -u - "$tmp/outcomes" <<'END'
column 1 watched 5=1 10=1
column 3 watched 5=0 10=0
END
grep -Fx 'leaders 8 support 8' "$tmp/plan" >/dev/null
diff -u - "$tmp/jobs" <<'END'
try 1 0 7 27 0000010000100000000000000000000000000000
try 3 0 7 27 0000010000100000000000000000000000000000
END

# Check the generated field experiment against the unchanged host as well.
"$tmp/control" "$(sed -n '2p' "$tmp/run1")" > "$tmp/reference"
cmp "$tmp/reference" "$tmp/run1"
# Hiding the tested attribute leaves a small but misleading survivor.
for state in base run1 run3; do sed '2d' "$tmp/$state"; done > "$tmp/hidden"
"$tmp/groups" a c d e f < "$tmp/hidden" > "$tmp/reduced"
grep -Fx 'predict absence if no other f within 19 support 4' "$tmp/reduced"
grep -Fx 'predict absence if no other f within 19 support 6' "$tmp/reduced"

# If the other tied trial was run first, ask again about the original layout.
{ cat "$tmp/base" "$tmp/run3"; sed '$s/.*/?/' "$tmp/base"; echo '!'; } > "$tmp/retry"
fit < "$tmp/retry" > "$tmp/next"
"$tmp/recount" a b c d e f < "$tmp/retry" > "$tmp/check"
cmp "$tmp/next" "$tmp/check"
grep '^try ' "$tmp/next" > "$tmp/again"
diff -u - "$tmp/again" <<'END'
try 1 0 7 7 0000010000100000000000000000000000000000
END
{ cat "$tmp/base" "$tmp/run1"; echo '!'; } > "$tmp/one"
fit < "$tmp/one" > "$tmp/refit"
grep -Fx 'predict absence if no other b within 4 support 14' "$tmp/refit"
grep -Fx 'leaders 1 support 14' "$tmp/refit" >/dev/null
test "$(tail -1 "$tmp/refit")" = 'no experiment'
{ cat "$tmp/train"; echo '!'; } > "$tmp/both"
fit < "$tmp/both" > "$tmp/refit"
grep -Fx 'predict absence if no other b within 4 support 22' "$tmp/refit"
grep -Fx 'leaders 1 support 22' "$tmp/refit" >/dev/null
{ cat "$tmp/base" "$tmp/run3" "$tmp/run1"; echo '!'; } > "$tmp/reversed"
fit < "$tmp/reversed" > "$tmp/reversed-fit"
tail -3 "$tmp/refit" > "$tmp/end"
tail -3 "$tmp/reversed-fit" | cmp - "$tmp/end"

# Issue both forecasts before observing either held-out outcome.
irregular=1100000000000010000100011001000001000000
wrap=1000000000100001000010000100001000010001
for target in "$irregular" "$wrap"; do
    sed "2s/.*/$target/;7s/.*/?/" "$tmp/base" >> "$tmp/questions"
done
cat "$tmp/train" "$tmp/questions" > "$tmp/predict"
fit < "$tmp/predict" > "$tmp/forecast"
grep '^forecast ' "$tmp/forecast"
test "$(grep -c '^forecast no other b within 4 ' "$tmp/forecast")" = 2
for target in "$irregular" "$wrap"; do
    "$tmp/world" "$target" proof >> "$tmp/proofs"
    "$tmp/control" "$target" > "$tmp/test"
    cat "$tmp/train" "$tmp/test" > "$tmp/with"
    fit < "$tmp/with" > "$tmp/after"
    grep -Fx 'test no other b within 4 matches 6 errors 0' "$tmp/after"
    cat "$tmp/base" "$tmp/test" > "$tmp/without"
    fit < "$tmp/without" > "$tmp/before"
    { cat "$tmp/hidden"; sed '2d' "$tmp/test"; } > "$tmp/lacking"
    "$tmp/groups" a c d e f < "$tmp/lacking" > "$tmp/reduced"
    grep '^test no other f ' "$tmp/reduced" | tail -1 >> "$tmp/hidden-errors"
    test "$(tail -1 "$tmp/reduced")" = abstain
    grep '^test self ' "$tmp/before" >> "$tmp/baseline"
    grep '^test self ' "$tmp/before"
done

cat "$tmp/hidden-errors"
diff -u - "$tmp/hidden-errors" <<'END'
test no other f within 19 matches 2 errors 2 first actor 0
test no other f within 19 matches 2 errors 1 first actor 0
END
diff -u - "$tmp/baseline" <<'END'
test self b=1 matches 8 errors 5 first actor 0
test self d=1 matches 8 errors 8 first actor 0
test self b=1 matches 8 errors 3 first actor 0
test self d=1 matches 8 errors 2 first actor 0
END

# The learner had no access to the rules. Compare its masks to the native
# zero proofs only after the predictions have been recorded.
awk '/^forecast / { print $NF }' "$tmp/forecast" | cmp - "$tmp/proofs"

# Anonymous reorder, a smaller rotated odd ring, and no informative move.
awk 'NR<=7 { x[NR]=$0 } END { print x[4]; print x[1]; print x[3]; print x[5]; print x[6]; print x[2]; print x[7]; print "!" }' "$tmp/base" > "$tmp/shuffle"
"$tmp/groups" q r s t u v < "$tmp/shuffle" > "$tmp/reordered"
grep '^try ' "$tmp/reordered" > "$tmp/actual"
sed '1s/try 1 /try 0 /;2s/try 3 /try 5 /' "$tmp/jobs" | cmp - "$tmp/actual"
printf '010010010\n101101101\n!\n' | "$tmp/groups" x > "$tmp/odd"
grep -Fx 'try 0 1 5 4 000010010' "$tmp/odd"
printf '1000\n0111\n!\n' | "$tmp/groups" x > "$tmp/single"
test "$(tail -1 "$tmp/single")" = 'no experiment'
printf '101010\n000000\n!\n' | "$tmp/groups" x > "$tmp/silent"
test "$(tail -1 "$tmp/silent")" = 'no experiment'
# Opposite polarity. The watch set includes the last position across the seam.
printf '100010000\n100010000\n101010110\n!\n' > "$tmp/positive"
"$tmp/groups" beacon marker < "$tmp/positive" > "$tmp/answer"
"$tmp/recount" beacon marker < "$tmp/positive" > "$tmp/check"
cmp "$tmp/answer" "$tmp/check"
grep -Fx 'try 0 0 3 2 010000001' "$tmp/answer"
echo 'ok  active experiments, direct recount, controls, refit, holdouts and abstention'
