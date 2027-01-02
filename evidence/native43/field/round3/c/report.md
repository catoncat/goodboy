# Goodboy 实际编译迁移

冻结交付为 solve.cpp，独立运行只读标准输入。SHA-256 见 hashes.sha。frozen.cpp 为首轮原版。没有读取第二批应用。

|first.boy|第一轮通过|最终通过|合计尝试|
|---|---:|---:|---:|
|首版|5/6|6/6|1091078|
|新版本|6/6|6/6|440199|

每个结果均由 Goodboy derive 验算 [-28,28]² 全部 3249 点后编译。首版对 bike_legs 给出的短式在 (-1,0) 失败，反馈后才通过。新版本首轮推导出 max(-x-2y,2x+y,y-x)，该项从 591946 次降到 3589 次。首版其余任务表明语义去重和反推仍有效。

对每个小整数斜率 (a,b)，取 min(f-ax-by) 得到紧贴数据的下支撑平面。取负实现对偶。先要求每个平面经过三个不共线观测，用子集动态规划选覆盖所有点的低成本组合。仍无解时允许弱支撑。复杂目标可先剥去一个简单的加项、减项或因子，再拟合平面，乘零处不约束商。尝试量沿用首版并计斜率检查与覆盖转移。无题目识别或存储的答案。

自造程序逐题对整个方域验证。200 题由首版 125 正确升至 143。另一组 160 道混合题，首版 74、仅支持平面 76、加残差 89。放宽替换短式的条件未改善结果，弃用。冻结后换随机观测位置及生成种子，首版 94 对、36 错、30 未解，新版 121 对、36 错、3 未解。以上自造题偏重分段线性结构，不能推断独立真实盲测成绩。有限样本仍可能漏掉整段行为。

在 third 内复跑，derive.sh 参数须为从未使用的输出前缀。

```sh
shasum -a 256 -c hashes.sha
nice -n 15 c++ -O3 -std=c++17 solve.cpp -lm -o solve
sh derive.sh replay
nice -n 15 python3 postfreeze.py solve
```

baseline*.log、final*.log 记录原版和新版，out*.boy、final*.boy 为对应编译器输出。observations.in 是用 capture 记录的两轮输入。harness.py、mixed.py、postfreeze.py 及对应的 .synth、.mixed、.postfreeze 原始输出均保留。
