# Goodboy 0.4 参赛研究

本报告区分已经公开的 0.3.0 和本地的 0.4.0-dev。公开版本见 [Goodboy 源码](https://github.com/catoncat/goodboy/tree/325b281cab5050e1462957d8e2158fa9d59aa315)和 [CompilerBench PR #47 的提交](https://github.com/CompilerBench/leaderboards/pull/47/commits/23870568f5d6d1ff612b619ea783ce6b9dfac0b9)。后面的数字来自本地 Linux ARM64 预演。

## 语言和参赛程序

| 项目 | 公开 0.3 | 本地 0.4 |
|---|---:|---:|
| 使用受检语法的参赛题 | 2 / 24 | 24 / 24 |
| 使用兼容语法的参赛题 | 22 / 24 | 0 / 24 |
| 使用受检语法的变更程序 | 1 / 8 | 8 / 8 |

原有的 mix 和 sort 之外，22 道题已全部迁移。普通程序、题目、共享辅助函数和变体使用同一套语言规则。运行 `make typed-jobs` 会分别对全部普通程序和替换八道题后的程序执行 `check --typed`，并把 CC 设置为不存在的路径。严格检查遇到兼容文件会报错。构建可执行文件时，编译器仍生成 C11。开发版在 Linux 上通过 libtcc 编译，发布版通过 GCC、汇编器和静态 musl 链接。

[语言说明](../../LANGUAGE.md)和[统计工具](../../examples/summary.boy)、[ASCII 过滤器](../../examples/upper.boy)展示了浮点数、方法调用、缓冲区和固定长度字节串。矩阵乘法、网格运算、压缩、散列和容器等仍由原生标准库实现。[类型绑定表](../../compiler/interfaces.h)给出了全部可调用接口。独立源码包里没有赛题、种子、参考答案、预编译对象或计时器。

## 同机三轮结果

0.4 在 20 道计时题中有 18 道比 TAS 7 快，落后的是 VM 和大整数。按上游口径计算，TAS 的 Peak 耗时是 0.4 的 **1.925 倍**。去掉加速幅度最大的生命游戏，对余下 19 题的单题中位数取几何平均，比值为 **1.706**。

| 同场指标 | Goodboy 0.3 | Goodboy 0.4 | TAS 7.114.514 |
|---|---:|---:|---:|
| 分组 Peak，μs，越低越好 | 1767.41 | 1758.87 | 3386.39 |
| 20 题单题中位数的几何平均，μs | 1737.34 | 1775.60 | 3537.73 |
| 单题中位数小于 1 ms | 5 | 5 | 0 |
| 启动，μs | 326 | 246 | 193 |
| 11 次完整开发循环，ms | 144.73 | 238.85 | 1465.91 |
| 源码 token 数 | 6308 | 7671 | 10033 |
| 修改 token 数 | 434 | 598 | 479 |
| 本机三人场得分，缺磁盘轴 | 58.8 | 55.6 | 35.6 |

[上游原始输出](contest.log)有两个名为 Goodboy 的行。6308 tokens 的 goodbase 是公开版，7671 tokens 的 goodboy 是本地受检版。参加者数量、硬件和计分维度都会影响得分，这三个数只适用于本场。上游对局[原始数据](contest.json)和[逐项复算](report.log)可交叉核对。全部 9 次出场完成，没有缺席或错误，480 个公开答案、五个规则文件、TAS 参赛代码和工具链标识都已对照 [TAS 的 PR 记录](../v3/tas7.json)复核。

0.4 的五道亚毫秒题是生命游戏 117 μs、树 314 μs、矩阵 404 μs、排序 794 μs 和摘要 858 μs。整个 Peak 还在毫秒级。0.3 和 0.4 的 Peak 相差约 0.5%，按不同次序聚合甚至会交换先后。三个单轮中，按单题比值取几何平均，0.4 对 0.3 的速度比分别为 1.001、1.040、0.775。不能据此认定 0.4 稳定更快。0.4 的完整开发循环比 0.3 多花约 65%，三轮都慢，是目前最明确的退步。

## 冻结之后重新取样

从 Linux 发布程序的 SHA-256 派生随机种子，重新选取 20 道题的小、大两档尺寸，每档四个新种子。树深度单独控制，避免指数增长。通过上游独立参考实现计算答案。两份发布程序均匹配 160 个新请求。每组各跑三轮，每轮至少完成全部请求，目标时间 70 ms，交替先后顺序。下表是 40 组配对时间比的几何平均。

| 输入集合 | 0.4 快于 TAS | TAS 耗时 / 0.4 耗时 |
|---|---:|---:|
| 小规模 | 17 / 20 | 1.613 |
| 大规模 | 17 / 20 | 1.715 |
| 合并 | 34 / 40 | 1.664 |

两档的 mix 和 lru、小规模 snapshots、大规模 bigint 落后。其中 mix、lru 四组差距约 1% 或更小。正式规模下落后的 VM 在两档新规模里都胜出。[新输入与参考答案](fresh-cases.json)、[原始计时](fresh.json)和[每组中位数](fresh.log)均已保留。这组短测与上游赛程的取样规则不同。

```sh
python3 -B tools/v3_blind.py --out evidence/v4/fresh.json
python3 -B tools/v4_holdout.py --upstream "$UPSTREAM" --clock "$CLOCK" \
  --programs "$APP04" "$APPTAS" --directory /tmp/goodboy-fresh
```

第二条命令使用同一个发布文件时生成同样的输入。CLOCK 指向用 `cc -O2 "$UPSTREAM/engine/clock.c"` 构建的计时器。APP04 和 APPTAS 是发布程序的路径，两个文件名应当不同。

## 哪一版更适合首次参赛

结论是先保留公开的 0.3。两版的执行耗时相近。0.4 自己检查了全部题目，源码多 21.6%，修改量多 37.8%，开发循环也明显变长。TAS 的启动时间和工具链大小仍占优。

把这次同机时间和内存的**分项比值**乘到 [TAS 7 的单轮 PR 数据](../v3/tas7.json)上，再按本地文件大小差额估算磁盘轴，能得到一个假设场景。每次只把一个 Goodboy 版本加进 [33 门语言的历史快照](../field.json)，同时把原有 TAS 替换为 TAS 7。快照对应[这一轮官方运行](https://github.com/CompilerBench/leaderboards/actions/runs/53102727553)。[复算脚本](../../tools/v4_report.py)先重放原榜确认得分与排名一致，每个场景都会重新计算权重。

| 假设情景 | Goodboy 分 | 同场 TAS 分 | 分差 |
|---|---:|---:|---:|
| 0.3，采用本机比值 | 83.00 | 80.56 | +2.45 |
| 0.4，采用本机比值 | 82.37 | 80.60 | +1.77 |
| 0.4 的开发、启动、运行耗时均增加 50% | 80.85 | 80.70 | +0.15 |
| 0.4 的三种耗时均翻倍 | 79.59 | 80.78 | −1.19 |

这些是假设推算，分差在显示前独立舍入。使用 M4 与 Neoverse N2 之间的相对速度可迁移、同等系统开销、单轮 TAS 数据可作参考等假设。磁盘估算使用[应用和工具链文件字节数](sizes.json)，缺少官方容器层和共享文件信息。0.3 的工具链按未压缩目录替换为相同 GCC 压缩包的大小计算。实际结果可能逆转，不能由表中数字确认官方第一名。

## 下一处瓶颈

[独立的开发构建实验](builds.json)每轮替换 mix 中的常量，变更顺序打乱，用 Python 独立重算新值并核对开发可执行文件。去掉一次预热，16 轮单次构建的进程 CPU 中位数如下。生成 C 与完整构建分开运行，时间不能直接相加。这里没有计入启动应用和测试的等待时间。

| 版本 | 只生成 C | 完整开发构建 | 生成 C 字节数 |
|---|---:|---:|---:|
| 0.3 | 1.443 ms | 6.580 ms | 25036 |
| 0.4 | 2.708 ms | 9.760 ms | 53679 |

[对照脚本](../../tools/v4_build.py)显示前端还可以继续减少临时变量和文本格式化，不过单看前端无法解释完整差距。下一轮应把同一个受检模块分别送入不同的开发构建路径，先分清解析 C、生成代码和链接各占多少。发布程序不必跟着改变。

通过[独立安装包复验](linux-rebuild.log)，从压缩和未压缩工具链产生的 Linux 发布程序逐字节相同，均为 145056 字节。SHA-256 为 `7fd66490af6495a91cdbe23b49ed9de302827ee6d39bdca35d4955bd83175a90`。运行需要 ARM64 和 ARMv8 加密扩展。

## 实验路径

- [筛法、树和浮点计算](numbers.md)用独立程序重新计算 32 套轨迹，每套比较 36 个双精度值。树按层生成，子树值从下往上合并。
- [集合与快照](data.md)利用只插入、无删除这一性质，以节点的创建顺序记录可见性。1 万次插入时，数组的初始有效载荷从 2440012 降至 160060 字节。这个口径不包括进程和分配器开销。
- [编译器和文本消融](ablation.md)解释了哪些递归调用需要回收内存，哪些单词不需要切片，以及何时适合一次分配整个字节串。
- [文本处理](text.md)、[四字节扫描](parse4.md)和 [VM 反例](vm4.md)同时记录了有收益和无收益的候选。表达式每轮仍从原始文本重新解析，VM 仍执行真实指令。
- [文件、编解码和大整数](library.md)保留了句柄错误、非法输入、空数据和动态增长的测试。[前端实验](emit.md)展示了如何保持有副作用的求值顺序。

## 正确性与复验

| 证据 | 覆盖范围 |
|---|---|
| [公开包复核](public-03-check.log)、[参赛目录复核](public-03-review.md)、[上游单元测试](public-03-upstream.log) | 重新下载和构建公开版本。上游 106 项，97 项通过，9 项因当前检出没有网站或计分数据而跳过 |
| [独立源码包测试](kit-test.log) | 空目录解包构建。开发和发布两种模式，含语义、诊断、递归、浮点数、字节串、文件、集合和文本 |
| [冻结程序的本机验证](final-host.log) | 24 条普通小例，24 条变更后小例，24 项错误期望、类型及越界检查，480 条公开答案，402 条额外答案和 131 条额外变更答案 |
| [语言检测](checked-sanitize.log)、[参赛程序检测](arena-sanitize.log) | 编译器、标准库和生成的本机程序在 ASan 和 UBSan 下复验。Linux 上游赛程另用未插桩的开发和发布工具链 |

```sh
make -j2 test NUMBERS=evidence/v3/v7.json
python3 -B tools/holdout.py "$UPSTREAM"
UPSTREAM="$UPSTREAM" sh tools/sanitize.sh
sh tools/checked_sanitize.sh
python3 -B tools/v4_report.py
python3 -B tools/emit4_jobs.py --read evidence/v4/final-emit
shasum -a 256 -c evidence/v4/sources.sha256
```

从研究目录执行以上命令。UPSTREAM 指向[上游基准](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241)的可信本地副本。对局引擎见 [PR #47](https://github.com/CompilerBench/leaderboards/pull/47)，只为 .boy 注册注释识别，五个规则文件的摘要与 [TAS 7 的单轮记录](../v3/tas7.json)一致。TAS 参赛程序来自 [PR #44](https://github.com/CompilerBench/leaderboards/pull/44/commits/ff841871e12fa192eddb02b0c8eaf43127feda46)，安装包由其 Dockerfile 的 SHA-256 校验。

从上游副本运行下列对局命令。临时目录中的 goodbase 是 PR #47 的公开参赛目录副本，goodboy 来自当前研究包，tas 来自 PR #44。三个工具路径分别指向对应版本的可执行文件。

```sh
PYTHON_CPU_COUNT=2 python3 -B arena.py fight goodboy goodbase tas --rounds 3 --all-must-show \
  --tool "goodboy-native:goodboy=$GOODBOY04" --tool "goodbase-native:goodboy=$GOODBOY03" \
  --tool "tas-tas:tas=$TAS7" --out /tmp/goodboy-compare.json
```

本机使用 Apple M4 上的 Debian 13 ARM64 虚拟机，2 个虚拟 CPU、1 GiB 内存，未启用官方 Docker 计分环境。两版 Goodboy 的工具链都用 `GOODBOY_PACK=0` 安装，省去每次发布时解压优化器的时间。该设置影响安装大小和发布构建，不改变开发构建路径。上游热运行每题至少一秒，取后半程的请求耗时中位数。Peak 先在每轮对每组四题取几何平均，然后对每组取三轮中位数，最后对五组取几何平均。题目胜负按单题三轮中位数比较。源码量、开发循环、启动、运行、内存和磁盘都影响总分。

[PR 检查](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md)与正式计分分开进行。单轮 PR 数据和本机三轮实验均无法代替合并后的 15 轮官方成绩。
