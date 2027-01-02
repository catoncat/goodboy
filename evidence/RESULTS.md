# Goodboy 0.1 参赛记录与性能证据

下文是第一版的冻结记录。最新版本已更新至 [Goodboy 0.2](upgrade/README.md)。

2027-01-01 · [公开编译器 b534068](https://github.com/catoncat/goodboy/tree/b534068e1083b3119bee12e0c837695cb7acd0cd) · [参赛 PR #47](https://github.com/CompilerBench/leaderboards/pull/47) · [参赛文件 56ff9a8](https://github.com/catoncat/leaderboards/tree/56ff9a881717d3b121199413c43836794be7d7af/fighters/goodboy)

**有争第一的实测依据，官方名次待定。** 已提交版本与 TAS 两个版本同机对照均有速度优势。正式排名还受开发循环、表达力、启动、内存、磁盘和其他参赛者的影响。[主办方流程](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request)先在 PR 中检查一轮，合并后用 15 轮计分。后续修改参赛程序或命令，合并后会[按需重测](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#numbers)。

## 已提交版与 TAS 的对照

| 同机对手 | Goodboy 耗时 | TAS 耗时 | Goodboy 更快的题数 | 速度比 | 两边都去掉 life |
|---|---:|---:|---:|---:|---:|
| [TAS 5.114.514](submission/goodboy-pair.log) | 0.6427 ms | 1.2419 ms | 19/20 | 1.93× | 1.69× |
| [TAS 6.114.514](submission/goodboy-tas6-pair.log) | 0.6348 ms | 1.1085 ms | 16/20 | 1.75× | 1.52× |

Apple M4 上的 Debian 13 ARM64 虚拟机，2 核、1 GiB 内存。每个对手单独和 Goodboy 测一轮，逐题交换先后顺序。使用原版 [clock.c](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/engine/clock.c)，每题至少 1 秒、至少 5 个答案，核对每个答案，取后半段中位数，再取 20 题几何平均。速度比为 TAS 耗时除以 Goodboy 耗时。表中两行分别对应两次运行。去掉一题仅为敏感度分析。

对手分别取自[榜单快照的参赛目录](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241/fighters/tas)和 [PR #44 的参赛目录](https://github.com/CompilerBench/leaderboards/tree/c8e8361034731947fb0a5baf09113ff34cd522e0/fighters/tas)。均校验发行包并按其清单编译。日志和 JSON 中的 `app` 为 Goodboy。保留了[文件摘要](submission/digests.txt)、[v5 原始记录](submission/goodboy-pair.json)、[v6 原始记录](submission/goodboy-tas6-pair.json)和[对照程序](../tools/duel.py)。

对 v6 耗时较高的是 squeeze +9.1%、nbody +4.4%、shapes +2.9%、mix +0.9%。一次对照无法确认小差距的稳定性。下一步应先重复 squeeze，再分别测匹配搜索与输出编码，避免在错误的环节优化。

## 能否拿第一

先用[全榜快照](field.json)复验 33 种语言的名次和一位小数得分。采用[历史三轮](optimized.json)相对 v5 的成本比和[实际文件差额](disk-optimized.txt)估算五个维度。对 Peak 单独把本次各组耗时比乘以对应对手的官方分组数据。v5 来自 15 轮榜单，v6 来自[官方 PR 单轮](tas6-estimate.md)。替换 TAS 并加入 Goodboy 后重新计算全榜权重。下表每行都固定其余五个维度。

| 情景 | Goodboy 推演分 | TAS 推演分 | 分差 | 模拟排名 |
|---|---:|---:|---:|---:|
| 对 v5，实测速度比 | 82.18 | 79.93 | +2.25 | 1 |
| 对 v6，实测速度比 | 82.16 | 80.77 | +1.39 | 1 |
| 对 v6，设 life 同速，其余不变 | 81.78 | 80.79 | +0.98 | 1 |
| 对 v6，设全部计时题同速 | 80.67 | 80.84 | −0.17 | 2 |

跨机器的速度比、启动抖动和 Docker 文件计量都可能移动这一分多的差距。单轮对照不能给出夺冠概率。最明显的代价是[开发工具链](goodboy-disk.txt)约 20.0 MB，对手 v5 约 0.98 MB。两份静态程序分别为 108,304 和 93,185 字节。启动复测中两边的先后顺序会变化，见[启动实验](startup-probe.md)。[历史压力测试](stress-model.txt)还讨论了内存和构建耗时一起上升的风险。

历史数据保留旧项目名 Racce、后缀 .ra 和当时的文件名。历史三轮配对中，开发循环为 149.82 对 805.81 ms，峰值耗时为 0.6741 对 1.2829 ms。[对照表](comparison.txt)可追溯每项改动。Goodboy 改名后另跑的[正式脚本本地单轮](submission/goodboy-fight.json)为 137.43 ms 和 0.6655 ms，缺少 Docker 磁盘数据。两组记录分别保留。

## 按参赛指南核对

- 提交只涉及 `fighters/goodboy/`、由 `arena.py ci` 生成的工作流和 `engine/filetypes.py` 注册 .boy 的一行改动。工具链源码下载地址锁定提交及 SHA-256。用公开包重新构建的工具链与本地安装逐文件一致。
- [24 道小题](goodboy-tiny.log)全部通过。24 个测试文件共 72 项预期值，另有八份变更、类型错误和越界示例。[完整对局日志](submission/arm64.log)以 480 right answers. 结束。[审查页](submission/review.md)未发现异常。[工作流和上游测试](submission/unittest.log)通过，69 项中有 9 项因缺少预生成网站或榜单数据跳过。
- [独立验证](submission/local-checks.log)包含官方 Python 参考实现生成的 402 个主程序及 131 个变更用例，同样在 ASan 和 UBSan 下重跑。另有 2,048 例排序和 2,184 例网格测试。直接向量下标受检查，原生 C 指针、别名和普通数组仍须自行保证安全。
- 使用 Apple container 验证 Debian ARM64 工具链和本地对局。未在本机运行官方 Docker 计分。是否接纳由主办方决定，状态见[官方检查](https://github.com/CompilerBench/leaderboards/actions/runs/53110312715)。

## 启发式实验如何改变程序

1. [稳定排序](order-learning.md)在 320 个留出样本上，比训练中最好的固定策略快 1.342 倍。公开的 24 个排序输入上，新旧策略都选计数排序。这个改动没有带来可确认的赛题收益。
2. [一对反例](locality-order.md)有完全相同的 49,152 个键，不同排列的最快算法却相反。比较相邻下降、跳跃距离和计数表访问区域后，删除了下降次数。区域数能解释部分差异，但会误判少量高重复键。补充重复度检查后，[84 个留出样本复测](locality-final.md)几何平均提升 1.123 倍，中位数持平。候选留在本地。
3. [矩阵乘法](mm-search.md)从显式展开改为成对载入的短循环，在训练时排除目标尺寸。通用实现对 9 个留出形状快 1.656 倍，已采用。[对象方法合成](shape-search.md)找到一套 7 字节控制参数，但 Linux 全程序收益有限，保留为实验。

### 生成键时同步计数

[先做三个版本的对照](bounded-order.md)，发现仅跳过扫描收益小，生成时顺便计数更有价值。直接采用会拖慢有序或稀疏输入。实验前端随后增加了 `rank` 语句，利用无符号移位或掩码提取值域提示，先观测前 32 项。值域太宽、短输入、单调前缀、提示不符或分配失败均回到普通稳定排序。保留全部键、完整排序下标和两种平键顺序。只在启用 `GOODBOY_EXPERIMENTAL_RANK` 时生效，未进入公开版。

[9 轮短测](rank-arm.json)按轮交替顺序，使用同一组 24 个种子，每轮每个版本计时 0.125 秒。正向耗时中位数从 319.73 降至 277.88 µs。逐轮速度比的几何平均为 1.087×，包含一次 504.48 µs 的慢样本。反向平键为 1.156×。按正常排序仅占 20 题之一估算，Peak 速度约增 0.42%，其他维度暂未计入。590 个排序用例中有 198 次融合和 392 次回退，另有 3 个独立调用程序的 132 组输入。复验工具见[完整程序对照](../tools/rank_ablation.py)。

## 离线复验

在项目根目录执行。第一条重放原来的六维推演，第二条用新对照替换 Peak，第三条验证实验代码。官方 Docker 数据可用时，用最后一条直接读取该轮数据，跳过本地估算。

```sh
python3 -B tools/next_tas.py
python3 -B tools/paired_report.py
make -j2 rank-study
python3 -B tools/next_tas.py --goodboy /path/to/goodboy.json
```
