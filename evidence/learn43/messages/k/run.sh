set -eu
cc -std=c11 -O3 receive.c -lm -o rx
for s in course dev new; do
 for n in bytes empty random shuffle; do
  ./rx "$n.bin" < work/$s.in > work/$s.$n 2>work/$s.$n.log
 done
done
python3 -B - <<'PY'
import check
for d in ('course','dev','new'):
 s,e,t,r,h=[check.run(d,n) for n in ('strong','empty','bytes','random','shuffle')]
 print('vs empty',sorted(t-e),sorted(e-t),'vs strong',sorted(t-s),sorted(s-t))
PY
