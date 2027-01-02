set -eu
mkdir -p work
python3 -B make.py
cc -std=c11 -O3 -DSTRATEGY='"strong.h"' driver.c -lm -o work/strong
for s in course dev new; do
 awk '(NR-1)%128<12' "$s.txt" > "work/$s.in"
 work/strong start.db < "work/$s.in" > "work/$s.strong"
done
sh run.sh
awk 'NR>42*128 && NR<=42*128+12' new.txt | ./rx bytes.bin > work/example.out 2> work/example.log
sed -n '43p' work/new.bytes | cmp - work/example.out
