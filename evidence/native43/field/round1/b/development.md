# 首轮冻结

源码在本目录 solve.cpp。SHA-256 为 `b87296976494c07d28c99a419342b493cfacdb49e219422f8c637259c78cbc8e`。未读取正式题，未调用模型或网络。正式成绩和与 DreamCoder 的比较均待独立裁判。

## 搜索原理

把小程序视为 12 维整数向量，按成本递增只保存每个向量的首个证据。负号用 -0 展开，按一元操作计费。每层用模 2^32 的线性投影把加减补式转成查表，命中逐项复核。乘法先检验整除，零点视为自由变量，最后可用非零坐标上的绝对商查表。最大最小值先检查单侧界，再合并等号成立的掩码。绝对值同时检测所有坐标的幅值，避免枚举符号组合。纯算术式若 12 个输出全正，优先加零下界，这是开发集选出的外推假设，可能误杀未见负值。

尝试量为插入候选次数（含重复）、加减查表、有效商查表、自由坐标配对复核、极值掩码配对探测及附加下界各计一次。不计哈希冲突探测和被整除预筛淘汰的因子。搜索不保证完备。

## 原始结果

work/ 下各版本有 cpp、out、time、score。按通过、误答、未解排列，base 为 37/2/25，size9 为 55/2/7，join 为 58/6/0，fold 为 62/2/0，neg 为 63/1/0，final 为 64/0/0。随包 judge 逐题核验见 judge.log。平均 52905.5 次，热态重复十批 640 题共 0.22 秒用户 CPU，峰值约 11.2 MiB，见 batch.time。

另用 work/novel.py 固定随机生成 96 题，按 117 个探针比较，非独立盲测。neg 为 73/20/3，range 广泛截断为 72/21/3，final 缩至纯算术为 73/20/3。输入、表达式、结果及计时为 novel.in、novel.key、*.syn、*.stime。开发集满分不能保证分布外正确。

## 在工作目录复跑

```sh
nice -n 15 sh -c '
set -e
c++ -O3 -std=c++17 solve.cpp -lm -o work/solve
cc -O2 judge.c -o judge
work/solve < dev.in > work/replay.out
i=0
while read -r p n; do i=$((i+1)); ./judge "$p" < dev/$i.txt; done < work/replay.out
work/solve < work/novel.in > work/replay.syn
python3 work/novel.py replay
'
```
