# Goodboy 0.3 对照记录

2027-01-01 · 本地开发版 · Apple M4 上的 Debian 13 ARM64 虚拟机 · 2 个虚拟 CPU、1 GiB 内存

**同机对跑胜过 TAS 5 和 TAS 7。官方排名尚未产生。** 同一份 Goodboy 发布程序在两场的综合时间分别为 573 和 1,307 微秒，绝对耗时受宿主负载和调度影响很大。不能据此承诺稳定在一毫秒内，也不能将不同场次的时间直接相除。

## 正式规则在本机的三轮结果

两场都使用上游 `arena.py fight --rounds 3 --all-must-show`、同样的题目和计时器。各自通过 480 个答案，24 个单元测试各改错一次、类型错误和越界读取均被拒绝，另通过八项变更。没有缺席或报错的轮次。各组先算组内四题的几何平均，再取三轮的中位数，五组再取几何平均得到 Peak。单题胜数用各题三个时间的中位数比较。峰值栏是热进程处理请求的综合时间。

| 场次与版本 | Peak，µs | 低于 1 ms 的题数 | 11 次开发循环，ms | 启动，µs | 源码 tokens | 变更 tokens |
|---|---:|---:|---:|---:|---:|---:|
| A · Goodboy 0.3 | 572.59 | 14 | 143.87 | 178 | 6,308 | 434 |
| A · Goodboy 0.2 | 594.31 | 13 | 134.37 | 233 | 6,277 | 431 |
| A · TAS 5 | 1,264.58 | 7 | 860.81 | 171 | 11,550 | 594 |
| A · TAS 6 | 1,325.80 | 6 | 867.50 | 92 | 10,131 | 486 |
| B · Goodboy 0.3 | 1,307.21 | 7 | 144.61 | 171 | 6,308 | 434 |
| B · TAS 7 | 2,492.07 | 0 | 981.24 | 163 | 10,033 | 479 |

- [A 原始数据](four.json)和[日志](four.log)中，Goodboy 0.3 对 TAS 5 和 TAS 6 各赢 19 题，分别输在 lru 和 mix。相对 0.2 的综合耗时下降 3.7%，单题只赢了 8 道，开发循环增加约 7.1%。明显受益的是 sort、vm、matrix 和 nbody。第三轮与另一个工具链打包重叠，所有选手的时间都明显变长，原始数据完整保留。仅用前两轮重算，0.3 为 567.1 µs，0.2 为 591.0 µs，TAS 5 为 1,251.4 µs。
- [B 原始数据](v7.json)和[日志](v7.log)中，TAS 7 与[其 PR 单轮结果](tas7.json)的源码指纹、命令、规则和答案一致。Goodboy 的 Peak 速度比为 1.906×，19 题更快，nbody 落后。去掉优势最大的 life，剩余 19 题逐题算速度比的几何平均为 1.728×。进入计时轮次前已结束其余打包与验证工作。B 场上游自带的机器校准循环相对 A 场的前两轮也明显变慢，无法由这些数据确定原因。
- [另做四轮交替短测](recheck.log)，每题每程序至少 150 ms，每轮覆盖 24 个输入，按题取中位数再算几何平均。Goodboy 0.3 对 0.2、TAS 5 和 TAS 7 分别为 1.025×、2.170× 和 1.880×。对 TAS 7 去掉 life 后为 1.648×。这次重测的原因是[第一次短测](short.json)中 TAS 7 的 shapes 有一次只处理了 23 个输入，改为每次至少跑完一遍再测，完整数据见 [recheck.json](recheck.json)。
- 进一步对[已冻结的 160 个新输入](blind-inputs.json)验证，20 题各两种不同规模，每组四个新种子，参考答案由上游 oracle.py 独立算出。各组交替三次，每次至少 70 ms。全部符合官方正确性口径。小规模 19/20 更快，大规模 18/20 更快，40 组速度比的几何平均为 **1.750×**。两组 lru 落后，mix 大规模慢约 0.1%。[逐组结果](blind.log)和[原始数据](blind.json)保留了这些反例。该实验不是主办方隐藏测试。

## 哪条规则带来了收益

起点是两个同样长度、跨度、键集合的输入，改变顺序后最快算法却反转。这个发现导向了[访问局部性实验](../locality-final.md)。后来发现正式规模中原有选择器已经选中了优胜算法，继续调阈值的价值有限。于是改问编译器能从生成键的程序中证明什么。

[编译器](../../compiler/affine.h)在表达式中证明仿射递推 `f(x) = a*x+b` 和输出位宽。对没有可观察副作用的生成器，可以预先展开四步，将一条串行链拆成四条独立的链。每个键、每条排序下标和最终状态仍完整生成。遇到函数调用、跨变量依赖或无法证明的情况，保留原顺序。[独立测试](../proven3.md)另换系数、位宽、重复率、长度和消费者。

[五组消融](ablation.log)共用同一份完整程序和同一份生成的 C。按正逆序交替八轮，全部开启时的程序与对局程序逐字节一致。时间波动明显，[各轮数值](ablation.json)比极值更有参考意义。

| 100,000 项稳定排序，包含生成、排序、归约与通信 | 中位数，µs |
|---|---:|
| 关闭新路径，沿用逐键判定和串行归约 | 438.46 |
| 仅利用已证明的值域 | 607.77 |
| 值域和四路生成 | 314.81 |
| 值域和四路归约 | 545.83 |
| 全部开启 | 314.35 |

四路生成的证据最明确。只利用值域反而更慢。全部开启与只开四路生成的总中位数接近，不能把每条改写的单独收益相乘。该优化也能用于普通的数组程序，无需运行时访问模型。

## 榜分估算

[复算结果](score.txt)先复现[榜单快照](../field.json)中全部 33 种语言的名次、选中实现和一位小数得分。再把 Goodboy 加进去，每次只放入 TAS 的一个版本。对每一组时间、内存和启动指标，用同机 Goodboy / TAS 比例乘上同版本 TAS 的官方值。源码直接计量，磁盘采用两者本地文件字节数之差加在 TAS 的官方值上。重新计算全场权重和每一场对决，因此新表中 TAS 5 的分数与原榜 80.9 有差异。

| 对手来源 | 投影 Goodboy | 投影 TAS | 分差 | 启动耗时为 TAS 两倍、启动内存和 Peak 持平时的分差 |
|---|---:|---:|---:|---:|
| [TAS 5，正式榜 15 轮](https://compilerbench.github.io/leaderboards/) | 83.55 | 79.84 | +3.71 | +0.84 |
| TAS 5，仅用场次 A 前两轮比例 | 83.28 | 79.86 | +3.42 | +0.85 |
| [TAS 6，旧 PR 单轮](../tas6-summary.json) | 83.37 | 80.70 | +2.67 | +0.44 |
| [TAS 7，新 PR 单轮](https://github.com/CompilerBench/leaderboards/actions/runs/53114277428) | 83.37 | 80.55 | +2.82 | +0.38 |

以上四个情景都排第一。最末列令启动时内存也与 TAS 持平，保留原来的开发循环、源码、额外内存和磁盘假设。这些假设不能给出胜率。实际比赛在 Neoverse-N2 上运行，内存统计存在下限，启动与指令调度受环境影响。Goodboy 0.3 的开发环境按文件统计约 13.08 MiB，TAS 7 约 1.02 MiB。Goodboy 的发布程序为 112,368 字节，TAS 7 为 86,137 字节。开发环境体积和启动时间都值得继续改进。

当前[公开工具链](https://github.com/catoncat/goodboy/tree/0e8d44e83761afd2d81afb4fb260c7828ee7f71f)和[参赛 PR #47](https://github.com/CompilerBench/leaderboards/pull/47)仍是 0.2。0.3 在本地使用 `--tool` 覆盖路径。尚未更新公开工具链或 Dockerfile，不能用旧 Dockerfile 复现这次实测。[官方流程](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request)以合并后 15 轮为正式成绩。

## 盲测之后的缓存实验

两组 lru 输给 TAS 7。检查 GCC 14 的输出，发现 C 代码中的条件选择被重新编成了有条件跳转。随机访问时，命中和未命中的次数接近，预测这种跳转很困难。把节点选择改为整数掩码，换一种写法让编译器可以直接计算该移除哪个节点。过期时间、容量、读写语义、越界检查均保留。将测试从两个版本的排名实验中隔离，避免按盲测结果回填旧分数。

[小实验](../../tools/cache4.py)同时试了两种表达式，分别对照独立的顺序数组模型，每种表达式检查 384 条轨迹、768,000 次操作。[Linux GCC](cache4-gcc.log) 上 select 在均匀访问时为 1.381×，TTL 访问为 1.417×，集中在少数热点时只有 0.781×。[Apple Clang](cache4-mac.log) 在均匀访问上为 0.991×。因此保留默认版，并对混合命中和未命中、使用 GCC 的工作负载额外提供可执行候选。

[重新冻结后换六种容量和六组长度](cache4-blind.log)，每组五个新种子，交替六轮。常规版和带 TTL 的变更版各 5/6 组变快，几何平均为 1.277× 和 1.248×，容量为 2 时两组都变慢。普通输入由官方 Python 参考程序核对。带 TTL 的官方参考程序每步线性扫描，大输入成本很高。中止了第一次额外实验，在 28 个小输入上核实独立有序映射模型，再用它检查容量大于 83 的四组 TTL 输入。该模型只用于额外实验，未修改引擎和正式对局。详见[原始数据](cache4-blind.json)及[测试代码](../../tools/cache4_blind.py)。

在 Debian ARM64 研究目录运行 `sh tools/cache4_release.sh build/mixed`，可从源码重建该候选。脚本在临时目录中生成和编译一个不同的库实现，不修改现有工具链。用 `python3 -B tools/cache4.py --read evidence/v3/cache4-gcc.csv` 和 `python3 -B tools/cache4_blind.py --out evidence/v3/cache4-blind.json` 复算。

[三份完整程序的四轮交替短测](cache4-all.log)每轮都检查 480 个答案。只换缓存实现，lru 从 1,664.39 降到 1,161.60 µs，TAS 7 为 1,621.74 µs。全部 20 题的逐题几何平均分别为 1,110.71、1,084.79 和 2,186.58 µs。其余 19 题的机器码布局与调度也可能影响时间，2.3% 的整套降幅还需长测。该候选独立构建的可执行文件与盲测文件逐字节一致。默认版和候选版的绝对耗时不能跨场次比较。候选版没有参与上述三轮长测或榜分推演。

## 语言和验证

[独立源码包](../../dist/goodboy-0.3.0-dev.tar.gz)的 SHA-256 是 `cba445bfd7ba21e9c46902773f0dc80351919af9e3733dc4bf90ad90a15c855c`。从空目录安装，发布程序与四方赛中使用的 0.3 逐字节相同，详见 [Linux 复验](linux-check.log)。源码包没有参赛代码、预生成答案、模型权重或机器码。研究目录另有[完整选手](../../fighters/goodboy/)。

- [编译器](../../compiler/checked.h)自己处理有类型的函数、跨文件声明、记录、数组、运算符和控制流，检查类型和整数运算，按从左至右的语义生成 C11。纯受检程序在找不到 C 编译器时也能运行 `goodboy check`。机器码仍由原生后端生成。Linux 开发版用 libtcc，发布版用 GCC 和静态 musl。
- 24 个赛题入口中，[mix](../../fighters/goodboy/jobs/mix.boy) 和 [sort](../../fighters/goodboy/jobs/sort.boy) 已用受检语法，其余 22 个沿用兼容模式，仍有原生指针和 C 类型语义。受检语法尚无浮点类型。当前能力和限制见[说明](../../LANGUAGE.md)。
- [计算器](../../examples/calc.boy)在两种构建下各通过 310 行输入，还有[跨文件账单](../../examples/ledger.boy)、[同分稳定排名](../../examples/standings.boy)和[进制转换](../../examples/numeral.boy)。[空目录测试](kit-test.log)和 [Linux 工具链测试](linux-check.log)包括 24 个独立诊断、每种构建 8 个运行时错误、12,489 个排序结果和 640 个递推结果。
- [受检语言消毒器测试](checked-sanitize.log)与[赛题消毒器测试](sanitize.log)使用 ASan 和 UBSan。后者包含 402 个常规输入、131 个变更输入和另外 240 个解释器答案。[macOS 全套测试](mac-test.log)还检查了 480 个官方答案以及故意写错的测试。
- [矩阵乘法](../matrix3.md)要求先证明乘积能精确表示，才允许融合乘加。内部有少量异常值时扫描可能浪费时间。[栈解释器](../vm3.md)在 GCC 上选了保留两个栈顶值的版本，淘汰了在 Clang 上胜出的批处理版。[天体模拟](../orbit3.md)在最后一次使用之后提前更新位置，独立比较了每个状态的 36 个浮点值。[缓存](../cache3.md)对照了 768,000 次操作，访问集中在少数键时仍可能退步。

对 8 MiB 按行输入，首次 Linux 内存测试受 Python 启动器的峰值影响，无法区分两种策略。换用[小型 C 父进程](../../tools/v3_memory.py)重新量了三轮。所有行都保留时峰值为 8,960 KiB，流式处理时为 640 至 744 KiB，包括通过函数、排序和归约读入的情况。[复测记录](rss.log)与 [macOS 复验](kit-test.log)方向一致。能逃出循环的对象仍由原作用域持有，不能提前回收。

## 复算和重跑

在研究目录内执行。前四条只读本地数据。分数计算不需要下载榜单，也不依赖第三方 Python 包。Python 最低版本为 3.11。

```sh
python3 -B tools/v3_report.py
python3 -B tools/v3_blind.py --out evidence/v3/blind.json
(cd dist && shasum -a 256 -c goodboy-0.3.0-dev.tar.gz.sha256)
cat evidence/v3/disk.log
make -j2 test NUMBERS=evidence/v3/v7.json
sh tools/checked_sanitize.sh
make research
```

在隔离的 Debian trixie ARM64 中，按[安装说明](../../README.md#linux-arm64-工具链)准备依赖。公开仓库目前安装 0.2，复测 0.3 须使用本地工具替换。实际测试使用了[参赛 PR 的引擎](https://github.com/CompilerBench/leaderboards/tree/06a19dd8a71eca5e241dc6212c5331138fa13129/engine)，与[上游基线](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241)的差异是注册 .boy 注释语法。计时、参考答案和计分规则均未改动。以下命令中的 UPSTREAM 指该上游基线的干净检出，TAS_PR 是 [TAS 7 参赛提交](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46)，TAS7 是按该提交 Dockerfile 校验的编译器绝对路径。只在独立目录中替换选手。

```sh
root=$PWD
lab=$(mktemp -d)
sh tools/kit-linux.sh "$lab/kit"
python3 -B tools/stage.py "$UPSTREAM" "$lab/arena"
mv "$lab/arena/fighters/tas" "$lab/tas5"
cp -R "$TAS_PR/fighters/tas" "$lab/arena/fighters/tas"
cd "$lab/arena"
python3 -B arena.py fight goodboy tas --all-must-show --rounds 3 \
    --tool goodboy-native:goodboy="$lab/kit/goodboy" --tool tas-tas:tas="$TAS7" \
    --out "$lab/measured.json"
cc -O2 engine/clock.c -o "$lab/clock"
"$lab/kit/goodboy" release "$lab/finalapp" fighters/goodboy/jobs/*.boy
(cd fighters/tas && "$TAS7" build --no-pe main.tas -o "$lab/tas7")
cd "$root"
python3 -B tools/v3_blind.py --generate "$UPSTREAM" --out "$lab/cases.json"
python3 -B tools/v3_blind.py --cases "$lab/cases.json" --clock "$lab/clock" \
    --compare "$lab/finalapp" "$lab/tas7" --out "$lab/blind.json"
sh tools/v3_ablation.sh "$lab/kit" fighters/goodboy "$lab/clock" "$lab/measured.json" "$lab/ablation"
python3 -B tools/v3_memory.py "$lab/kit/goodboy" tests/regions.py
```

四方赛另将原 PR 的 0.2 选手复制为 goodbase，将 [TAS 6](https://github.com/CompilerBench/leaderboards/tree/c8e8361034731947fb0a5baf09113ff34cd522e0/fighters/tas) 复制为 tasnext，TAS 5 保留原名。每个版本用各自发布的工具链。原始源码指纹和顺序在 [four.json](four.json)。[磁盘脚本](../../tools/v3_disk.sh)记录了本次虚拟机内使用的具体目录布局，按设备和 inode 去重，统计开发环境和发布程序的文件字节数。官方的 Docker 文件系统差分仍须由 CI 测量。
