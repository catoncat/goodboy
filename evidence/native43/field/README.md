# 五组独立研究，三轮冻结

[六个 Codex 对话](sessions.tsv)的记录均为 gpt-6.3-astra、max。五个对话分别从空工作目录开始，研究同一个问题。第六个对话独立编写两份应用。前三个错误分派的子任务在执行研究前失败，全部排除。研究对话各自有上下文和工作目录，共享一台机器。隔离依靠任务约定和分开提供文件，操作系统没有强制禁止跨目录访问。

五组收到[同一研究问题](prompts.md)、[接口与资源约定](environment.md)、同一份 64 题开发集及裁判。首轮无既有策略、成绩、长度目标或指定路线。各组独立冻结，未相互交换解法。由主会话串行复编和评判。各目录中的个人报告保留其原有开发记录，所指工作目录和自造数据属于相应对话。此归档保留每一版求解器和统一裁判的原始结果，可从生成器再建公共开发题与复核题。

## 第一轮

每题给 12 行，只能输出一个表达式或放弃。独立裁判再检查 116 行。首轮按通过数优先，平均每题约 3 ms CPU 为目标。各组自行定义尝试次数和内部预算，不能用下表衡量更换单个引导器的效果。该问题另有[同一搜索器实验](../guide/README.md)。

| 组 | 正确 / 92 | 错 | 放弃 | CPU 微秒 / 题 |
|---|---:|---:|---:|---:|
| A | 76 | 11 | 5 | 1917 |
| B | 75 | 14 | 3 | 1714 |
| C | 76 | 12 | 4 | 1147 |
| D | 75 | 14 | 3 | 1338 |
| E | 78 | 11 | 3 | 1150 |

[逐题表达式与首错](round1/results.csv) · [批次及源码摘要](round1/results.log)。92 题包含 16 道重组题、12 道其他题及 64 道与开发题共用生成器的新题。重组题有一道和历史课程重复，五组都通过全部 16 题。独立研究者没有收到课程。样本一致仍可能误答。

## 第二轮

冻结第二版后在预留的[另一批输入](reserve.txt)上比较两版。包括对五组保密的 100 道旧课程及 64 道用另一份库生成的新题。课程在主会话的经验学习实验中已使用。每个程序整批预跑一次，随后三次检查输出是否一致，取子进程 CPU 平均，含批次输入输出，另计编译和裁判。时间受共享机器影响。

| 组 | 正确 / 164，初版 → 次版 | 次版误答 / 放弃 | 源码字节 | CPU 微秒 / 题 |
|---|---:|---:|---:|---:|
| A | 149 → 150 | 9 / 5 | 8340 → 4669 | 1505 → 308 |
| B | 152 → 152 | 11 / 1 | 6609 → 4168 | 1349 → 640 |
| C | 154 → 156 | 8 / 0 | 10305 → 4971 | 691 → 134 |
| D | 153 → 154 | 10 / 0 | 6064 → 5687 | 985 → 373 |
| E | 155 → 154 | 10 / 0 | 7586 → 4692 | 753 → 255 |

[首版](round1/next.csv) · [首版计时](round1/next.log) · [次版](round2/next.csv) · [次版计时](round2/next.log)。C 组在自造的确认题上还少过了两题，详见[研究记录](round2/c/report.md)。没有每种分布都更好的版本。

工具链采用与 [C 组第二版](round2/c/solve.c)逐字节相同的 [search.c](../../../compiler/search.c)。把子表达式在 12 个点上的输出排成列。若最外层是最大或最小值，两个子表达式必有一个在首行命中目标。固定这一列，它第一次未命中的那一行就指定了另一列必须命中的值。按该值直接取候选，再核对 12 行。加减乘则由三个观测反推搭档，用索引取交集。这个搜索有界，会漏掉表达式。

## 第三轮

独立作者的[单车调度](../../../tests/native43/apps/first.boy)用于修改或保留方案。五组可以看第一份源码，在真实工具链运行。第二份[立体声处理](../../../tests/native43/apps/second.boy)留到冻结后。两份都是为实验独立新写的命令行应用，验证了[业务输入和边界](../../../tests/native43/apps/cases/NOTES.md)。只推导每个应用的六个整数观测，没有合成完整的调度、音频流或文件处理程序。尚无外部生产应用数据。

第一份应用中，单靠短引导通过 5/6。第四项在第一次猜测后被输入 (−1,0) 推翻，[E 初版](../transfer/discovery/e-4.log)和 [C 次版](../transfer/c2/c-4.log)给出了同一条修正式。内置组合通过 [6/6](../transfer/first/results.csv)。第二份应用的[五组冻结版](round3/blind/results.csv)和[当时内置版](../transfer/second/results.csv)均为 **5/6**。没有一个从原有整数表达式中找到正确的向下取整。接入实验的代价包括构建原应用、读取全域、重试、生成、重新编译及比较。上面的微秒数仅是前两轮的批处理搜索耗时。

开封后，主会话在 [transfer.h](../../../compiler/transfer.h) 加入另一条求解路径。对每个读数 z 和正分母 d，读数意味着 d·z ≤ a·x+b·y+c ≤ d·z+d−1。先取边界两端读数差，缩小 a 和 b 的候选范围，再取全体样本给出的 c 的区间交集。这条路径读完整网格，改变了搜索空间和信息量。求出[向下取整的中声道](../transfer/repaired/native-1.boy)，包括负奇数的情形。[修订结果](../transfer/repaired/results.csv)是事后回归。另有[随机 140 个网格及 21 个反例](../transfer/bands.log)。新功能适用于受限的有理仿射取整函数，超出取值域、分母或表达能力就可能失败。

## 复跑

从研究包根目录运行。一次只启动一组，使用系统 C11、C++17 和 Python 3。复跑测量值会变化。逐题表不包含时间。外部搜索器路径会关闭内置完整网格求解。

~~~sh
make -s kit
D=$(mktemp -d)
E=evidence/native43/field
T=tests/native43
nice -n 15 python3 -B "$T/fields.py" first "$D/r1.csv" "$E"/round1/*/solve.c*
nice -n 15 python3 -B "$T/fields.py" second "$D/retest.csv" "$E"/round1/*/solve.c*
nice -n 15 python3 -B "$T/fields.py" second "$D/r2.csv" "$E"/round2/*/solve.c*
cmp "$D/r1.csv" "$E/round1/results.csv"
cmp "$D/retest.csv" "$E/round1/next.csv"
cmp "$D/r2.csv" "$E/round2/next.csv"
nice -n 15 sh "$T/apps/verify.sh"
nice -n 15 sh "$T/apps.sh" "$D/r3" second "$E"/round3/*/solve.c*
cmp "$D/r3/results.csv" "$E/round3/blind/results.csv"
nice -n 15 sh "$T/apps.sh" "$D/new" second native
cmp "$D/new/results.csv" evidence/native43/transfer/repaired/results.csv
nice -n 15 python3 -B "$T/bands.py"
~~~
