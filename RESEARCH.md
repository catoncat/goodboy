# Goodboy 研究记录与复验入口

这份记录来自早期的开发目录。早期版本号、对局和测量仅说明各自的历史条件。当前源码与入门示例请从 [项目首页](README.md) 进入。旧的本机构建包、发布操作日志和官方 CI 下载物未随 Git 历史归档。

早期项目名 Racce 留下了[标志草图](design/racce.svg)和[位图预览](design/racce.png)。当前使用 Goodboy。

开发目录的 `make research` 会生成 0.4.3-dev 源码包和本地研究包。实验版可以从纯批量定义推导增量程序，从交互中发现隐藏状态，还能从已验证的小程序中提炼新的函数。参见[实验与反例](evidence/native43/README.md)、[语言说明](LANGUAGE.md)和[完整的包裹应用](examples/parcels.boy)。

```sh
make -s -j2 kit
build/goodboy check --explain examples/parcels.boy
printf '132?-?1\n' | build/goodboy run examples/parcels.boy
```

### 改了一条旧记录，下一步还该怎么做？

[印刷店](examples/printshop.boy)给出原始卡纸记录、检修规则、机器用时和交付目标。作者只写如何从头计算最长连续卡纸，没有写更正一条记录时怎样更新它，也没有指定何时该问纸卷宽度。两种推导可以用在一起。

```sh
make -s -j1 kit
d=$(mktemp -d)
build/goodboy controller "$d/shop" examples/printshop.boy
"$d/shop"
printf 'wide\n' | "$d/shop" 2
"$d/shop" 2 4 || test "$?" -eq 3
```

第一次直接走通用机。补记第 3 次卡纸后，先问宽度，再用对应专机。第 5 次也补记后，剩余时间不足以保证交付。三次调用共用一个可执行文件。参见[修改历史](design/EDITS.md)、[从目标生成行动程序](design/ACTION.md)和[独立验收与代价](evidence/dual43/README.md)。

### 从旧题学习怎样搜索

`sh tests/practice43/demo.sh` 会从两批旧练习各学一次，再让 Goodboy 校正四块接错线的电子展签。同样保证最坏只需四次观察，展开的搜索节点从 3,123 减到 1,226。其他问题也可能退步。经验只在显式指定 `--memory` 时生效。参见[亲自试一次](design/PRACTICE.md)和[三轮独立检验与反例](evidence/practice43/README.md)。

### 拿反例检验搜索经验

`sh tests/refine43/demo.sh` 会从规则表中学出删动作的条件，在收箱与送件题上质疑两代搜索经验，再把刚发现的反例教给下一代。三轮新题中，单纯重练被挑出的旧题有时更省。实验入口与默认工具链分开。参见[演示与用法](design/REFINE.md)和[三轮成绩与对照](evidence/refine43/README.md)。

### 让编译器改掉自己的猜想

在[装箱](examples/cartons.boy)中写明容量与最小箱数的条件，在[结算](examples/settlement.boy)中指定营业日期，在[订单](examples/event_charges.boy)中只写全历史收费规则。编译器能用实际反例更换公式、改变查询顺序，或重建需要保存的状态。所有替换都经过独立于提案器的核验。使用范围、编译开销和退步见[两轮封存试验](evidence/find43/README.md)。

```sh
make -s -j1 kit
build/goodboy run --explain examples/settlement.boy -- 10 2
build/goodboy run --explain examples/cartons.boy
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
```

在本机用 `make bundle` 生成的源码包可以在没有 Python 的环境里构建和运行。要复核提案器、原始反例和逐题结果，请在开发源码目录中运行 `make -s -j1 find-study`。

### AI 改小镇，一秒能做到哪一步

```sh
make -s -j1 kit
printf 'grace\n+\n' | sh tools/town.sh
```

[小镇实验](evidence/town43/README.md)从三户都欠 10 元的账本开始，结账时改变旧债规则。四个独立的 Astra Max 对话分别写出两项陌生要求的普通函数和最小值约束。第五个对话为避难所决定一次捐赠。可复验每份补丁、两份表面相同的历史和整条因果变化。

## 两分钟内试跑

需要支持 C11 的本机编译器、make、POSIX shell 和 Python 3.11 或更高版本。macOS 下使用系统 Clang。下面的命令不需要网络。

```sh
make -j2 example
build/goodboy check examples/ledger.boy examples/ledger_lib.boy
build/goodboy run examples/summary.boy -- 2 4 4 4 5 5 7 9
make typed-jobs
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- tea 149 3
printf '2 + 3 * (9 - 4)\n' | build/goodboy run examples/calc.boy
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
printf 'median 19 200 21\n' | build/goodboy run examples/median.boy
printf 'records 0 10 3\n' | build/goodboy run examples/records.boy
printf 'records 0 10 3\n' | build/records
make -j2 test NUMBERS=evidence/v3/v7.json
make bundle
printf 'sort 2774813107 100\nlife 2774813107 16 4\n' | build/arena
```

[median.boy](examples/median.boy) 对三次读数取中位数，输出 `00000015`，即十进制 21。[records.boy](examples/records.boy) 独立于赛题，输出 `00000004`。最后两行查询分别输出 `47f83380` 和 `79c50e86`。参赛程序有 24 个入口和 8 份变更实现。单元测试每题三个预期值，另有故意写错的类型和越界测试。

## 让编译器自己寻找算法

研究包提供以下离线工具。[未来观察实验](evidence/v42/future.md)从允许的操作和可观察结果推导保留状态，能找出令两段历史产生差异的最短后续。[离线合成器](evidence/v42/offline.md)接收普通 Goodboy 二元费用函数。[意图语言原型](evidence/v42/intent.md)进一步把事件类型、顺序和输出时机写进源程序，能据此排除不合法的算法。这些工具生成可独立编译的 `.boy`，无需调用模型。以此前未使用过的输出目录为例。

```sh
make -s kit
tools/goodboy-intent build tests/invoice.intent build/invoice-example
printf '%s\n' '[{"revision":0,"country":0,"tier":1},{"revision":1,"country":0,"tier":2}]' | tools/goodboy-intent run build/invoice-example
```

这两笔的期望费用为 88。输出目录中的 `program.boy` 是选择后的源码，`proof.json` 保存核对记录和候选计时。原型的输入规模与语义边界见[实验报告](evidence/v42/intent.md)。它没有进入已发布的工具链或参赛 PR。

## 让程序自己找出该记住什么

[离线发现工具](evidence/memory/README.md)从未来可观察的差别推导状态和更新公式。给定一份有序对合同，下面的命令会推导出一个累加量，运行后得到总额 16。

```sh
make -s kit
tools/goodboy-solve tests/parcels.future build/parcel-example
printf '%s\n' '[{"weight":1},{"weight":3},{"weight":2}]' | tools/goodboy-future run build/parcel-example
```

它也能处理[可信的 Python 规格](evidence/memory/cli.md)。这类规格会在本机执行。用 `python3 -B tools/remember/replay.py` 可不经搜索，复核六个生成程序的证书和源码。此功能保存在研究包，公开的 0.4.2 和参赛程序保持原样。

## 优化证据

[0.4.2 实验记录](evidence/v42/README.md)汇总本轮数据和复验方法。上轮数据保存在 [0.4.1 对照](evidence/v41/README.md)。[0.4.0 记录](evidence/v4/README.md)对应冻结的 0.4.0-dev 研究包。[0.3 对照记录](evidence/v3/README.md)保留上个版本的对局。另有0.2 交付报告（历史上的本地交付记录）和[0.1 历史对照](evidence/RESULTS.md)。实验代码与正式程序分开，推理时不运行搜索器。训练数据、官方参考答案和计时器都不链接进程序。

| 实验 | 复验命令 | 做了什么 |
|---|---|---|
| [缓存与过期](evidence/v42/lru.md) | `make -s build/test-lru42 && build/test-lru42` | 每步对照年龄顺序、返回值和链表链接 |
| [增量链接](evidence/v42/native.md) | `python3 -B tests/native42.py "$GOODBOY04"` | 与全新 Linux 构建逐字节比较，包括 3073 个整数的替换 |
| [快照树和字节处理](evidence/v42/choices.md) | `python3 -B tools/v4_pairs.py --read evidence/v42/pair.json` | 复算双字节转移的收益，记录被放弃的候选 |
| [语言与编译器](evidence/v4/emit.md) | `make checked-test` | 检查递归调用、参数求值顺序、文件和缓冲区的作用域 |
| [数学与数组](evidence/v4/numbers.md) | `python3 -B tests/v4_numbers.py --upstream "$UPSTREAM"` | 改变输入规模，逐位核对天体轨迹 |
| [集合](evidence/v4/data.md) | `python3 -B tests/v4_data.py --arena "$UPSTREAM"` | 验证历史查询、短键和队列 |
| [文本](evidence/v4/text.md) | `python3 -B tests/v4_text.py --arena "$UPSTREAM"` | 换输入检查解析器、虚拟机和文本处理 |
| [通用库](evidence/v4/library.md) | `python3 -B tests/v4_library.py --arena "$UPSTREAM"` | 验证编解码、日期、文件和大整数 |
| [有界键与四路递推](evidence/proven3.md) | `make checked-test` | 用符号运算证明递推关系，核对每个键、排序、末态与副作用 |
| [浮点乘法](evidence/matrix3.md) | `python3 -B tools/matrix3.py` | 精确证明通过时合并乘加，高精度输入保留原路径 |
| [解释器](evidence/v41/vm.md) | `python3 -B tests/vm3.py --sanitize` | 按跳转入口分块，将连续压栈操作合入消费它们的指令 |
| [缓存](evidence/cache3.md) | `python3 -B tools/cache3.py --study` | 合并查询与填充，对照命中率与过期策略 |
| [天体模拟](evidence/orbit3.md) | `python3 -B tools/orbit3.py --help` | 逐位比较 36 个状态值并交叉测量 GCC 和 Clang |
| [稳定排序](evidence/order-learning.md) | `python3 tools/learn_order.py --replay evidence/order-m4.csv` | 从成本实测重新拟合浅决策树 |
| [计数表访问局部性](evidence/locality-final.md) | 见文末复验命令 | 比较同一批键按不同顺序输入时的算法选择 |
| [边生成边计数](evidence/RESULTS.md#生成键时同步计数) | `make rank-study` | 0.2 已启用，验证完整排列、相同键顺序和普通排序回退 |
| [矩阵乘法](evidence/mm-search.md) | `python3 tools/mm_search.py` | 在 ARM64 枚举 48 种寄存器布局，排除目标形状训练 |
| [对象方法](evidence/shape-search.md) | `python3 tools/search_shapes.py --out build/shapes-experiment` | 合成等价算术表达式，比较两种存储宽度，保留为独立实验 |
| [有序性](evidence/policy-m4.csv) | `make probe` | 比较已排序、打乱和不同键域 |
| [排序与归约](evidence/fusion-m4.csv) | `make fusion` | 对照实验。直接归约不产生完整排列，赛题没有采用 |

带 3 的历史研究脚本以 0.3 源码形状为准，复现时请用对应的 0.3 研究包。替换机器再次训练时，请用 `python3 tools/learn_order.py --csv build/order.csv`。只有明确传入 `--install` 才会替换源码里的规则。即使一个策略在合成数据上领先，也需独立复核实际应用。

## Linux ARM64 工具链

在有 GCC、binutils、libc6-dev、musl-tools、musl-dev、tcc、libtcc-dev、xz-utils 和 xzdec 的 Debian trixie ARM64 中，从根目录执行以下命令。目标目录须尚不存在。发布程序需要 ARMv8 加密指令扩展。

```sh
sh tools/kit-linux.sh "$PWD/build/linux-kit"
export PATH="$PWD/build/linux-kit:$PATH"
goodboy build build/dev fighters/goodboy/jobs/*.boy
build/dev --test fighters/goodboy/tests/*.boy
goodboy release build/release fighters/goodboy/jobs/*.boy
```

开发构建每次完整检查源程序。Linux ARM64 上，libtcc 首次链接后会将布局保存在 `OUTPUT.gbo`，其中不含整数池的内容。生成代码、整数池大小、安装位置和工具链标识全部匹配时，用本次的常量重新写出整个程序。请使用可信构建目录，保留编译器的旁文件名，并为并发构建指定独立输出。开发程序依赖工具链所在位置。发布构建用 GCC、汇编器和静态 musl，生成独立可执行文件。优化器以 XZ 包安装，每次发布构建在输出目录临时展开，退出时清理。需要约 45 MiB 临时空间。用 `GOODBOY_PACK=0` 安装可以省去解包时间，并增加常驻磁盘占用。两种方式都只预编译标准库。

从仓库根目录运行 `docker build --platform linux/arm64 --target native-dev fighters/goodboy` 会下载并校验固定版本 0.4.2 的源码，然后构建工具链镜像。实测使用 Apple container 上的 Debian 虚拟机，未运行 Docker 守护进程。

## 早期比赛复验

以 [CompilerBench af68be6](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241) 的可信本地副本为准。将 UPSTREAM 设为该目录，NUMBERS 设为[官方 numbers.json](https://compilerbench.github.io/leaderboards/data/numbers.json) 的本地路径。

```sh
make -j2 test NUMBERS="$NUMBERS"
python3 tools/holdout.py "$UPSTREAM"
make sanitize UPSTREAM="$UPSTREAM"
python3 tools/compare.py evidence/arm-fight.json evidence/optimized.json
python3 tools/calibrate.py evidence/optimized.json evidence/disk-optimized.txt
python3 -B tools/next_tas.py
# tools/upgrade_report.py 另需历史交付日志，公开源码未附。
python3 -B tools/v3_report.py
python3 -B tools/v41_report.py
python3 -B tools/v42_report.py
```

将 `GOODBOY04` 设为自行安装的 0.4.2 可执行文件绝对路径，并在 PATH 中提供 TAS。`tools/stage.py` 将可信的上游副本复制到一个新目录，在其中注册 .boy 的注释语法并原样复制本地参赛目录。再运行 `arena.py ci` 生成工作流。这些命令不会覆写上游源目录或对外提交。下面的本地对局需要 Goodboy 和 [TAS 的赛用版本](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/fighters/tas/Dockerfile) 在 PATH 上。首次统计 token 需要下载官方分词表。

```sh
python3 tools/stage.py "$UPSTREAM" build/rehearsal
cd build/rehearsal
python3 arena.py ci
python3 arena.py ci --check
python3 arena.py review goodboy
PYTHON_CPU_COUNT=2 python3 arena.py fight tas goodboy --rounds 3 --all-must-show --tool goodboy-native:goodboy="$GOODBOY04" --out ../new.json
```

当时依照[官方流程](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request)，PR 单轮检查验证正确性，合并后才运行 15 轮正式计分。本地模拟只用来决定优化方向。

### 做完 100 道题，再遇到一道陌生题

[实验记录和复验入口](evidence/learn43/README.md)包含学习前后、主动练习、随机练习和删除经验的逐题对照。实验版的 `study`、`reflect` 和 `infer` 在本机运行。它们处理有界整数问题，仍会误答。现有编译流程不自动启用这些策略。

## 仪器的第 24 次测量

[陌生世界](evidence/outer43/README.md)探索不认识按钮含义时如何构造尺子和反向操作。[跨代实验](evidence/culture43/README.md)比较了传递程序、只看部分真实行为和完全从头开始。[唯一性实验](evidence/cert43/README.md)进一步检验哪些正确答案能由已知证据唯一推出。

[完整的 Goodboy 示例](examples/instrument.boy)每次从八个开关里选一组设置，最多测量 24 次。只要读数确定、无噪声且最多依赖四个开关，它就能判定现有观察是否足以唯一恢复整个函数。以下重放独立作者第 7 号仪器的实际读数。可以换成逐行应答的设备。

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

最后一个问题是 164，最终一行是 `= 165 2233001100112233`。输入输出约定见[语言说明](LANGUAGE.md)。

## 有多少开关起作用，由证据决定

[开放式辨识](examples/inquire.boy)允许零到八个开关影响结果。它提出规则，主动找规则会给出不同答案的位置，并且每次都指出一个没被检查过的条件。第 24、48、96 次的整表预测均可撤回。带上 `verify` 会追加 160 次测量，核实整张表。

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire < evidence/open43/analysis/replies.txt
build/inquire verify < evidence/open43/analysis/miss-replies.txt
```

第一台在第 49 次测量时推翻了旧预测。第二台让同一份错误答案稳定了 60 步，第 234 次才暴露唯一的例外。见[盲测、逐条规则核验与重放](evidence/open43/README.md)。
