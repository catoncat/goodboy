#!/bin/sh
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
o="$root/examples"
g="$root/build/goodboy"
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-stream.XXXXXXXX")
trap 'rm -r "$d"' EXIT
cd "$d"
"$g" check --explain "$o/event_charges.boy" 2>trace
cat trace
grep -q 'refute' trace
grep -q 'verified 64/64' trace
"$g" release fast "$o/event_charges.boy"
"$g" build batch --discovery=source "$o/event_charges.boy"
# Every length-five word over four symbols and undo, checking each prefix.
awk 'BEGIN {for(i=0;i<3125;i++){n=i;for(j=0;j<5;j++){printf "%s",substr("0123-",1+n%5,1);n=int(n/5)}print ""}
print "0123--123-3-89/23";print "-----";print "012012332-323-23"}' > edits
./fast < edits > got
./batch < edits > want
cmp got want
# Independent enumerator, including / whose unsigned event is UINT32_MAX.
awk '{n=0;print 0;for(i=1;i<=length;i++){
  c=substr($0,i,1);if(c=="-"){if(n)n--}else a[++n]=(c=="/"?3:c%4)
  v=0;for(x=1;x<=n;x++)for(y=x+1;y<=n;y++)for(z=y+1;z<=n;z++)
    if(a[y]==2 && a[z]==3)v+=a[x]==0?7:(a[x]==1?11:0)
  print v
}}' edits > oracle
cmp got oracle
"$g" emit --explain --discovery=once "$o/event_charges.boy" >once 2>log
grep -q 'refute' log
grep -q 'source: batch replay' log
grep -q 'gb_log_push' once
sed 's/ with undo//;s/undo due;/append due, due;/' "$o/event_charges.boy" > simple.boy
"$g" emit simple.boy > simple.c
if grep -Eq 'gb_log_|gb_fn2\(\(GbArray\)' simple.c; then exit 1; fi
"$g" build simple simple.boy
"$g" build reference --history=batch simple.boy
./simple < edits > a
./reference < edits > b
cmp a b
# Replace only the kernel and loop nest. Dense transitions, four positions,
# nonlocal comparisons, branches, overlapping subsequences and u32 wrap.
cat > dense.boy <<'BOY'
fn tariff(a:u32,b:u32,c:u32,d:u32) -> u32 {
    if a == d && b != c { return 4294967295u; }
    if c == 0u || 12u / c == 6u { return b + a * d; }
    return (a ^ c) + b * d;
}
fn bill(xs:[u32]) -> u32 {
    var v = 0u;
    each i in len(xs) { each j in i { each k in j { each l in k {
        v = v + tariff(xs[l] % 3u, xs[k] % 3u, xs[j] % 3u, xs[i] % 3u);
    }}}}
    return v;
}
BOY
sed -n '/^fn main/,$p' "$o/event_charges.boy" >>dense.boy
"$g" build dense --explain dense.boy 2>trace4
grep 'verified 81/81' trace4
"$g" build direct --history=batch dense.boy
./dense < edits > a
./direct < edits > b
cmp a b
grep -q '^4294967295$' a
# A reachable trap must survive as an actual runtime trap in both modes.
sed 's/return 7u;/return 7u \/ open;/' "$o/event_charges.boy" > trap.boy
"$g" build trap --explain trap.boy 2>log
grep -q 'possible trap' log
grep -q 'source: batch replay' log
"$g" build reftrap --discovery=source trap.boy
for binary in trap reftrap; do
    printf '123\n' | "./$binary" > /dev/null
    code=0
    printf '023\n' | "./$binary" > "$binary.out" 2>"$binary.err" || code=$?
    test "$code" = 2
done
cmp trap.out reftrap.out
cmp trap.err reftrap.err
echo "OK $(wc -l < edits | tr -d ' ') histories, $(wc -l < got | tr -d ' ') readings per variant"
