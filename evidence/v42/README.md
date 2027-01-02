# Goodboy 0.4.2 与 0.3、TAS 7 的同机对照

[Goodboy 0.4.2](https://github.com/catoncat/goodboy/releases/tag/v0.4.2) 用公开默认工具链在低负载 Linux ARM64 上跑完三轮，**分组 Peak 459.26 μs，LRU 349.92 μs，综合分 57.5**。本场 Peak 进入 1,000 μs 以内，LRU 每轮都快于 TAS 7，综合分每轮都高于 0.3。上游核验的 20 题共 480 个答案全部正确。

**这是本地对局，成绩非官方。** 三名选手中包含两个版本的 Goodboy。没有运行本地 Docker，未测镜像磁盘占用，该项双方各计 50 分。正式榜单只会有一个 Goodboy，合并后 15 轮的机器、选手阵容和磁盘读数都会影响排名。下文分别保留低负载复测、高负载初测和独立诊断，场次之间不合并。

## 低负载复测 · 公开默认工具链

| 指标 | Goodboy 0.3.0 | Goodboy 0.4.2 | TAS 7.114.514 |
|---|---:|---:|---:|
| 综合分，越高越好 | 56.5 | **57.5** | 36.1 |
| 分组 Peak，μs | 564.87 | **459.26** | 1125.88 |
| LRU，μs | 877.08 | **349.92** | 805.50 |
| 开发循环，ms | 134.29 | **117.88** | 864.06 |
| 启动，μs | 170 | 174 | **73** |
| 20 题中位时间的几何平均，μs | 562.47 | 459.25 | 1122.42 |
| 低于 1000 μs 的题数 | 14 | 17 | 8 |
| 源码 token | 6308 | 8022 | 10033 |
| 变更 token | 434 | 523 | 479 |

[上游日志](replay.log)记录了三名选手的构建、变更、错误输入检查、三轮对局和 480 个正确答案。[完整读数](replay.json)含九条运行记录，无缺席或报错。[复算结果](report.log)的后半部分对应本场。上游输出将两个版本都显示为 Goodboy，可用源码 token 数区分。分组 Peak 先在每轮对每组四题取几何平均，再对每组取跨轮中位数，按上游舍入与对数口径合并五组。单题胜负按各自三轮中位数比较。

| 轮次 | 0.4.2 Peak，μs | 0.4.2 LRU，μs | TAS 7 LRU，μs | 0.4.2 综合分 | 0.3 综合分 |
|---|---:|---:|---:|---:|---:|
| 1 | 460.41 | 362.50 | 805.50 | 57.2 | 56.4 |
| 2 | 455.23 | 349.92 | 813.58 | 57.6 | 56.5 |
| 3 | 460.05 | 339.92 | 775.00 | 58.1 | 57.2 |

- 相比 0.3，0.4.2 的 Peak 耗时少 18.7%，开发循环少 12.2%，13 题更快。落后的七题为 mix、nbody、words、parse、vm、markdown 和 squeeze。0.4.2 启动也稍慢，源码和变更 token 更多。
- 相比 TAS 7，分组速度比为 2.452×，LRU 耗时少 56.6%。20 题中 19 题更快，nbody 为 700.40 μs，慢于 TAS 的 670.92 μs。0.4.2 仍有 mix、shapes 和 vm 超过 1,000 μs。
- 三轮算术校准用时为 146、154、169 ms。与下方初测相比，机器负载明显降低。两场使用的 0.4.2 发布程序[二进制逐字节相同](machine.log)，不能把跨场耗时下降归功于代码优化。

## 高负载初测 · 本地展开工具链

| 指标 | Goodboy 0.3.0 | Goodboy 0.4.2 | TAS 7.114.514 |
|---|---:|---:|---:|
| 综合分，越高越好 | 57.5 | **58.3** | 34.2 |
| 分组 Peak，μs | 3001.69 | **2662.29** | 6674.24 |
| LRU，μs | 4341.02 | **2823.44** | 3598.17 |
| 开发循环，ms | 381.89 | **269.55** | 2800.29 |
| 启动，μs | 654 | 881 | **489** |
| 20 题中位时间的几何平均，μs | 3073.05 | 2714.29 | 6407.66 |
| 低于 1000 μs 的题数 | 4 | 3 | 0 |
| 源码 token | 6308 | 8022 | 10033 |
| 变更 token | 434 | 523 | 479 |

[初测日志](contest.log)与[完整读数](contest.json)包含九条运行记录、分组前的逐题时间、480 个预期答案和机器校准读数。[独立复算](report.log)的前半部分与本场上游排名相同。

- 0.4.2 相比 0.3，Peak 耗时少 11.3%，开发循环少 29.4%。LRU 相比 TAS 少 21.5%。相对 TAS 分组速度比 2.507×，20 题中 17 题更快。落后三题是 mix、nbody、markdown。
- 各轮 0.4.2 对 0.3 的综合分分别为 55.6 对 59.1、60.8 对 55.9、59.3 对 55.1。LRU 与 TAS 也是首轮落后、后两轮领先。0.4.2 的第一轮 Peak 为 4734 μs，第二轮 1824 μs，第三轮 2662 μs。全部保留。
- 测试时宿主机负载很高，部分时段也有低优先级的本地测试。三轮算术校准用时从 411 到 1181 ms，最快与最慢相差近三倍。三轮可以筛选方向，无法确认稳定领先。上一场 0.4.1 测到的 1597 μs 来自另一次对局，那一场同版本 0.3 为 1806 μs。两个场次的绝对时间不可直接比较。
- 仅就这一场，达到 1000 μs 仍需缩短 62.4%。

## 语言和离线发现

[新语言原型](intent.md)与[独立合成器](offline.md)均保存在研究包。它们可以在没有模型服务的机器上发现、编译并核对一类新程序。[流式排序实验](live.md)记录了沿用中间结果的收益和限制。以上实验没有参与三方对局。

[未来观察原型](future.md)把允许追加、撤销和观察的结果写成语言语义。它能合成状态、寻找最短区分操作，并检查旧状态是否丢失新规则需要的信息。

## 实验和反例

| 主题 | 如何区分方案 |
|---|---|
| [LRU](lru.md) | 同时读取请求节点和可能淘汰的节点。用混合操作、过期、容量为二、时钟回绕和两条随机流检查失效条件。 |
| [编译器](native.md) | 分离可复用的链接布局和当前整数池。热构建与全新构建逐字节对照，变更代码和安装位置触发重新链接。 |
| [前端](lang.md) | 对照生成的 C 和诊断文本，检查注释、空白、源文件与词数上限。 |
| [数字与对象](num.md) | 对比位图周期筛、互斥的对象状态更新和未保留的天体模拟候选。 |
| [文本](text.md) | 将分词变为通用 Scanner 接口。对照 JSON 字节转义，放弃收益不稳定的 Markdown 候选。 |
| [快照、短键与正则](choices.md) | 以插入时间表示版本，按前缀定位子树。对比 3 种短键处理方式，用等价字母类合并自动机转移。 |

另有两项后续研究，**均未纳入 0.4.2，也未计入上述成绩**。[Magellan](magellan.md)从轮转订单推导周期排名，比较相同评估预算下的策略与新内核。[从输入反例到合成排序](discovery.md)记录另一组排序策略实验及独立检验。

## 复验环境

采用 Apple M4 上的 Debian trixie ARM64 虚拟机，2 个虚拟 CPU、1 GiB 内存。上游基线是 [af68be6](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241)。只注册 .boy 注释语法，并在独立目录放入选手。计时、裁判答案及计分规则不变。旧版使用 [Goodboy 0.3](https://github.com/catoncat/goodboy/tree/325b281cab5050e1462957d8e2158fa9d59aa315)，通过编译器版本和历史程序的字节比对确认。TAS 使用[公开参赛快照](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46)，按该目录的 Dockerfile 检查了工具链摘要。此对照仅适用于上述版本。

两场使用 `--tool` 直接指定编译器。低负载复测按[参赛 Dockerfile](../../fighters/goodboy/Dockerfile)校验[固定公开源码](https://github.com/catoncat/goodboy/tree/179ef03e17e70630ed9afbb670ba9201f5c1c97a)，使用默认 XZ 打包的优化工具，全部 61 项文件与命令指纹匹配参赛 PR 的 [8a05f40](https://github.com/catoncat/leaderboards/commit/8a05f404e2579c0b242c0b9ed7eda7f2a3a95f33)。高负载初测使用本机源码安装，`GOODBOY_PACK=0` 使优化工具保持展开。当时 Dockerfile 仍记录上一个提交，这是两场 Goodboy 参赛指纹的唯一差异。

[公开回验](public-verify.log)比较了编译器、开发运行库和完整发布程序。[机器与二进制摘要](machine.log)中，公开构建 `/publicapp` 和本地构建 `/final` 的 SHA-256 均为 `0960da6f7e9c95820082aef05698971ef973671514bef82b10c457a02b9be6e2`。安装目录文件共 13,700,858 字节，发布程序 132,768 字节。这两个数字不能替代 Docker 文件系统差分。

两场之间还用公开默认工具链单独跑过[一轮](exact.json)，[480 个答案](exact.log)全部通过，Peak 为 2824.90 μs。该轮未并入任何三方分数。

## 独立诊断

- **低负载 Linux 发布程序。** [三轮独立计时](quiet.json)交替运行三个发布程序，每题每轮至少 1 秒，全部访问 24 个输入。用相同的分组口径[复算](quiet.log)，0.3、0.4.2、TAS 7 的 Peak 分别为 566.47、451.33、1128.72 μs，LRU 分别为 877.96、337.58、781.46 μs。[原始日志](quiet-raw.log)末行的 peak 对逐题中位数直接取几何平均，和分组 Peak 的计算顺序不同。这里只测发布程序，不产生综合分。
- **开发循环。** [九轮交错测试](loops.json)每轮重建工作区，轮换编译顺序。只并行执行计时外的编辑，11 次构建和答案核验逐个进行。[结果](loops.log)中 0.3、0.4.1、0.4.2 的整轮墙钟中位数为 336.94、378.85、296.45 ms。0.4.2 对前两者各赢 8/9 轮，配对速度比分别为 1.133× 和 1.191×。其首次构建与核验中位数 42.93 ms，慢于 0.3 的 24.97 ms，后续中位数从 27.91 降至 21.32 ms。
- **macOS 发布程序。** [三轮原始数据](macpeak.json)和[分组复算](macpeak.log)给出的 0.3、0.4.2 Peak 分别为 3058.57、2370.94 μs，LRU 分别为 2611、1906 μs。这组没有 TAS，不能与 Linux 场次直接比较绝对时间。

## 交错测试和未见输入

[十轮交错短测](hot.json)依次比较 0.4.1、0.4.2 和 TAS 7，每轮交替运行顺序。每个进程至少访问全部 24 个输入，窗口至少 35 ms。表中数值为每题中位时间。胜局和速度比对每对同时段的 0.4.2 与 TAS 单独计算，不能用中位数之比代替。完整十项见[复算输出](holdout.log)。

| 题目 | 0.4.1，μs | 0.4.2，μs | TAS 7，μs | 配对速度比 | 对 TAS 胜局 |
|---|---:|---:|---:|---:|---:|
| lru | 1969.10 | 1315.23 | 2066.43 | 1.563× | 10/10 |
| snapshots | 3558.60 | 1839.86 | 8008.84 | 4.596× | 10/10 |
| sieve | 3208.07 | 1239.02 | 8999.22 | 6.302× | 10/10 |
| mix | 8939.31 | 8852.01 | 8490.12 | 0.956× | 4/10 |

[固定发布程序的摘要](fresh-cases.json)决定另一组随机输入。对每道题生成两个规模，每个规模四个请求，独立启动三次并轮换顺序，每次至少运行 70 ms。[原始计时](fresh.json)和[日志](fresh.log)完整保留。Goodboy 两个构建均通过 160 个请求。TAS 7 通过 159 个。比较程序发现不一致后按设计以非零退出，未把该组算作 Goodboy 的胜利。其余 39 组中 37 组更快，配对时间比的几何平均为 1.946×。LRU 小规模 1.538×，大规模 2.259×。mix 小规模为 0.999×，Markdown 大规模为 0.904×。

[逐项重放](snapshot-check.log)将差异定位到 `snapshots 389580926 4733`。用[独立的持久树](../../tools/holdout42.py)复算，第 3580 次查询在版本 914 查值 0，最后访问的节点是 135。正确累积值为 `4b87d2f9`。把 0 同时当作尚未查询的标记，会使这次查询提前结束，得到 `481ad2a0`，与所测 [TAS 快照](https://github.com/CompilerBench/leaderboards/blob/ff841871e12fa192eddb02b0c8eaf43127feda46/fighters/tas/jobs/snapshots.tas)一致。两个单节点请求同样复现。该输入来自额外实验，不能改变任何正式对局的胜负。

## 验证和复现

- [本机完整验证](mac-test.log)覆盖 480 个计时输入、24 个变更答案、402 个额外常规请求、131 个额外变更请求、错误预期、类型错误和越界读取。集合程序的[独立对照](data.log)在开发和发布各覆盖 248 个常规请求和 51 个变更请求。
- [ASan 和 UBSan 的赛题验证](sanitize.log)、[语言与运行库验证](checked-sanitize.log)及[从发布包新目录开始的全套测试](kit-test.log)通过。
- 上游[单元测试](upstream.log)共 106 项，97 项通过，4 项需要正式成绩，5 项需要已构建的网站，故这 9 项跳过。上游 [ci --check](ci.log) 与[审查页](review.log)通过。干净检出没有正式成绩文件，单独运行 `arena.py verify` 会跳过。两场三方对局与单独一轮对照均由 `arena.py fight` 在写出数据前调用上游 `numbers.verify`。
- [公开发行物](release.log)已下载回验，两个附件分别与本地构建逐字节相同。[研究包](../../dist/goodboy-0.4.2-research.tar.gz)包括赛题和在本机复验所需的实验材料。独立工具链源码包不含参赛程序、参考答案或编译缓存。

以下命令在研究包根目录复算，不重新计时。第一条同时核对两场的规则、答案、代码计数和参赛指纹，先输出高负载初测，再输出单独对照和低负载复测。

```sh
python3 -B tools/v42_report.py
python3 -B tools/holdout42.py
python3 -B tools/v4_pairs.py --read evidence/v42/hot.json
python3 -B tools/loops41.py --read evidence/v42/loops.json
python3 -B tools/peak42.py evidence/v42/quiet.json
python3 -B tools/peak42.py evidence/v42/macpeak.json
```

复现实测时，以[0.3 的步骤](../v3/README.md)准备上游隔离副本 `ARENA`，分别在 `fighters/goodbase` 和 `fighters/goodboy` 放入两个版本的选手，TAS 替换为上面记录的提交。`GB03` 和 `TAS7` 为对应编译器绝对路径，`SRC042` 为通过上述 Dockerfile 摘要校验后解开的公开源码目录。以下命令从研究包根目录运行，结果另存到临时目录。

```sh
LAB=$(mktemp -d)
(cd "$SRC042" && GOODBOY_PACK=1 sh tools/kit-linux.sh "$LAB/kit")
GB042="$LAB/kit/goodboy"
(cd "$ARENA" && python3 -B arena.py fight goodbase goodboy tas \
    --rounds 3 --all-must-show --tool "goodbase-native:goodboy=$GB03" \
    --tool "goodboy-native:goodboy=$GB042" --tool "tas-tas:tas=$TAS7" \
    --out "$LAB/new-match.json")
```

单独复验 Linux 发布程序时，用同一批选手和答案，计时器直接编译自上游。脚本交替运行三个程序，最后一条按分组口径复算。

```sh
cc -O2 "$ARENA/engine/clock.c" -o "$LAB/clock"
(cd "$ARENA/fighters/goodbase" && "$GB03" release "$LAB/v03" jobs/*.boy)
(cd "$ARENA/fighters/goodboy" && "$GB042" release "$LAB/publicapp" jobs/*.boy)
(cd "$ARENA/fighters/tas" && "$TAS7" build --no-pe main.tas -o "$LAB/tas7")
python3 -B tools/duel.py "$LAB/clock" "$LAB/new-match.json" \
    "$LAB/v03" "$LAB/publicapp" "$LAB/tas7" --seconds 1 --rounds 3 --out "$LAB/quiet.json"
python3 -B tools/peak42.py "$LAB/quiet.json"
```

重跑开发循环还需在同一隔离副本的 `fighters/goodprev` 放入 0.4.1 的选手，并将 `GB041` 指向其编译器。

```sh
python3 -B tools/loops41.py --upstream "$ARENA" \
    --kits "goodbase=$GB03" "goodprev=$GB041" "goodboy=$GB042" --out "$LAB/loops.json"
```
