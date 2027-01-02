# Goodboy 0.4.1 与 0.3、TAS 7 的同机对照

**0.4.1 已发布并更新到 [PR #47](https://github.com/CompilerBench/leaderboards/pull/47)。** 这次的分组 Peak 快于两个对手，综合分仍然落后于 0.3。只有 5 题进入一毫秒以内。下面是一次本地三方模拟，缺少官方 Docker 磁盘读数，无法确认官方名次。

## 三轮完整对局

| 同一台 Linux ARM64 虚拟机 | Goodboy 0.3.0 | Goodboy 0.4.1 | TAS 7.114.514 |
|---|---:|---:|---:|
| 本场综合分，越高越好 | 58.9 | 55.7 | 35.4 |
| 分组 Peak，μs | 1806.20 | 1596.74 | 3517.47 |
| 20 题中位数的几何平均，μs | 1872.22 | 1664.03 | 3586.66 |
| 开发循环，1 次干净构建和 10 次修改，ms | 159.58 | 287.69 | 1539.52 |
| 启动，μs | 317 | 293 | 246 |
| 虚拟机，μs | 5014.94 | 2953.65 | 5917.54 |
| 大整数，μs | 7780.88 | 3082.96 | 5717.25 |
| 低于 1000 μs 的题数 | 6 | 5 | 0 |
| 源码 token | 6308 | 8072 | 10033 |
| 变更 token | 434 | 518 | 479 |

[上游输出](contest.log)、[原始记录](contest.json)和[独立复算](report.log)保留全部轮次。原始表中两个 Goodboy 依靠 token 数区分。三名选手都完成全部三轮，480 项答案与固定的 [TAS 7 对照](../v3/tas7.json)一致。上游脚本本机运行时缺失的磁盘轴双方各计 50。

- 0.4.1 有 19 题快于 TAS 7，落后的一题为 LRU。按分组 Peak，TAS 耗时是 0.4.1 的 2.203 倍。去掉收益最大的生命游戏，另 19 道按单题时间比取几何平均仍为 1.870 倍。
- 相比 0.3，0.4.1 的 Peak 用时低 11.6%，14 题较快。三轮各自的单题几何平均速度比分别为 0.989、1.740、1.104。轮间波动大，实测优势不能当作每轮都能复现的保证。
- 低于一毫秒的是生命游戏 138 μs、树 398 μs、矩阵 534 μs、排序 592 μs 和摘要 848 μs。分组 Peak 要进入一毫秒以内，仍需再减少约 37.4% 的时间。
- 以发布程序摘要作为随机种子，[换种子和规模复验](fresh.log)覆盖 20 题的 40 组分布，两个程序都答对了全部 [160 个新请求](fresh-cases.json)。0.4.1 有 38 组更快，时间比的几何平均为 1.899 倍。落后的两组是小规模 mix 和大规模 LRU。[三轮原始记录](fresh.json)使用短测，每组目标 70 ms。

## 开发循环为什么落后

完整对局中，0.4.1 第一轮第 9 次等待了 224.2 ms，第三轮首次构建等了 157.3 ms。首轮、第二轮和第三轮修改后单次等待的中位数分别为 13.12、13.86、12.83 ms。这两次异常足以改变整轮成绩。原始计时包含它们。首轮期间主机还在运行低优先级源码包测试，现有记录不能定位尖峰的具体原因。

随后只对开发循环做了[额外九轮实验](loops41.log)。每轮重新准备项目，三个版本分别经历一次全新构建和十次编辑。每次由上游代码修改源码和对应的测试，三个独立项目在计时之外并行等待文件时间戳。每次只计一个版本，轮换次序。上游时钟包含编译、所有单元测试和 24 次实际运行。详见[脚本](../../tools/loops41.py)及[297 条计时](loops41.json)。

| 9 轮中位数，ms | 0.3.0 | 冻结的 0.4.0-dev | 0.4.1 |
|---|---:|---:|---:|
| 11 次完整开发循环 | 153.45 | 241.84 | 152.91 |
| 首次构建与运行 | 13.32 | 20.51 | 19.15 |
| 编辑后构建与运行 | 13.68 | 21.34 | 13.12 |

0.4.1 比旧 0.4 九轮都快，配对速度比中位数 1.583。对 0.3 赢 7 轮，差异很小。首次构建仍比 0.3 慢。0.4.1 在这 99 次循环里最长一次 43.50 ms，未复现百毫秒级尖峰。

**敏感性分析**。只用九轮开发循环中位数替代同场两个 Goodboy 的对应读数，其他各项不动，推算 0.3 为 58.038，0.4.1 为 58.011。两者接近，尚无证据说明新版综合分已经反超。[复算脚本](../../tools/v41_report.py)也列出了使用历史 33 门语言快照和 TAS 单轮数据的假设情景。磁盘是按[工具链与应用文件大小](sizes.json)做的差量估算，没有测量正式镜像层，不能作为上榜预测。

### 编译器单独计时

在[从 GitHub 下载并重建的工具链](public-verify.log)上，每轮修改整数、编译并用独立计算结果核对可执行文件。去掉一轮预热后，取 16 次子进程 CPU 时间的中位数，单位为 μs。下列各实验与完整开发循环的端到端计时分开。

| 对照 | 基线 | 0.4.1 |
|---|---:|---:|
| 同一套冻结 0.4 程序，前端输出 C | 2507.5 | 1857.0 |
| 同一套冻结 0.4 程序，修改后完成构建 | 9090.0 | 3783.0 |
| 各自的参赛程序，0.3 与 0.4.1 修改后完成构建 | 6361.0 | 4481.5 |
| 独立双文件命令行程序，0.4.1 全新构建与编辑后重建 | 3614.0 | 1778.5 |

[固定程序](ab-final.json)和[各自程序](published-build.json)来自同一个双版本脚本，字段 v03 指基线、v04 指候选。另一个[独立程序](../../tools/native41.py)在两个文件中同时改变数量、单价和运费，16 对全胜。检测对象文件的实际复用，随后将加法改成减法，确认重新生成对象，最后删除缓存再建一次。[原始记录](native41.json)。

### 发布后继续验证的候选

LRU 在本场是唯一慢于 TAS 的题。尝试在命中与淘汰的选择之前读取最旧节点的后继，分别在改链之前和之后取队尾。两个方案各自核对了 768,000 个操作。[公开规模短测](cache41.log)配对快约 4% 至 5%，但提前取队尾的版本在重复键上只有原速度的 79%。延后取队尾的版本在[新分布](cache41-fresh.log)中，普通模式 3/6 胜，过期模式 5/6 胜。两个方案都保留在[实验工具](../../tools/cache41.py)中，发布程序和 PR 不含这些变更。

## 版本与边界

[Goodboy 0.4.1 源码](https://github.com/catoncat/goodboy/tree/18e4e94037383b10b6756e9bb3e1be7711f5b51e)和[发布页](https://github.com/catoncat/goodboy/releases/tag/v0.4.1)提供独立语言工具链。24 个任务、8 个变更和通用辅助程序都通过 Goodboy 自己的检查。旧式 C 任务及其独立解析器已移除。任务程序与普通命令行程序共用同一套名字解析、类型和求值规则。标准库仍含原生 C 实现，发布构建仍使用 GCC 和静态 musl。

[提交给 CompilerBench 的改动](https://github.com/CompilerBench/leaderboards/pull/47/commits/c918e5ffd940ac5227b6d2df4a5f29bb45b4b888)把安装脚本指向固定提交，校验 GitHub 源码归档的 SHA-256。发布页的独立源码包只含语言、示例与语言测试。有 93 个文件，全部逐字节匹配发布提交。研究包另含本地实验、赛题和测量记录。

## 反例与取舍

- **编译**。同一份程序，数字改变不一定改变机器指令。原生开发构建在类型检查时分开记录整数值和使用位置。完整检查每个文件，只有生成的代码与工具链标识一致，才可复用旁边的 `.gbo` 可重定位对象。影响递推、范围证明或表达式结构的改动如果改变了生成代码，就会重新编译。每次重新链接本次常量。独立的发布构建完全保留常量优化。[表达式消融](emit.md)固定原始 25 个源文件，[跨文件编辑测试](../../tests/incremental41.py)覆盖改变签名、操作数交换、边界、错误后旧程序仍可执行等行为。
- **虚拟机**。[第一种合并方法](vm-linux-first.log)在 M4 的 Clang 上有效，在 Linux GCC 上配对比仅 1.003。第二种把跳转目标作为合并边界，在块内将相邻取数指令并入消费者，必要时仍实际读写操作数栈。普通程序每次循环从 29 次调度降到 12 次。[同一编译器的三方实验](vm-linux-block.log)与[解释器说明](vm.md)包含测试。第三种把更多栈值存进临时槽，公开程序可以不发生物理压栈。它在[进一步对照](variants.log)中更快，考虑到[栈机要求](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/docs/JOBS.md)，提交使用第二种。56 个程序、546 个答案在两种构建和消毒检测下都通过。
- **大整数**。[乘法对照](big.md)固定乘数块数的乘积，改变两侧的比例。平衡乘法能从分治获益，长短悬殊时补零的代价会盖过收益。按两侧实际长度选择四行卷积或分治。测试逐位核对了 1,820 条十进制字符串，最长 32,808 位。
- **源码**。[控制时间和内存的实验](expression.md)比较了 CSV、表达式求值和 Markdown 的不同实现。三者减少了变更量，实际栈机需要更多指令装配代码。最终源文件总 token 数以本次对局记录为准。

## 复验

从研究包根目录运行以下命令。UPSTREAM 指向 PR 的本地检出。语言测试和实验代码使用 Python 3.11 或更高版本，运行上游引擎需要满足上游的 Python 版本要求。

```sh
make -sj1 test example NUMBERS=evidence/v3/v7.json
python3 -B tools/holdout.py "$UPSTREAM"
UPSTREAM="$UPSTREAM" sh tools/sanitize.sh
sh tools/checked_sanitize.sh
python3 -B tests/vm3.py --sanitize
python3 -B tests/big41.py --sanitize
python3 -B tools/v4_pairs.py --read evidence/v41/hot.json
python3 -B tools/v41_report.py
shasum -a 256 -c evidence/v41/sources.sha256
```

上游本机对局在 Debian trixie ARM64 虚拟机内运行。主机 Apple M4，虚拟机分配两个 CPU 和 1 GiB 内存。引擎采用[原 PR 上的版本](https://github.com/CompilerBench/leaderboards/tree/23870568f5d6d1ff612b619ea783ce6b9dfac0b9)。保留原来的参赛目录为 goodbase，复制本次提交的目录为 goodboy，另使用 [TAS 7.114.514 的参赛目录](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46/fighters/tas)。除工具链路径外，计时和校验脚本不作修改。TAS 是这次固定的对手版本。没有以这些数据断言当前线上排名。

```sh
PYTHON_CPU_COUNT=2 python3 -B arena.py fight goodbase goodboy tas --rounds 3 --all-must-show \
  --tool "goodbase-native:goodboy=$GOODBOY03" --tool "goodboy-native:goodboy=$GOODBOY041" \
  --tool "tas-tas:tas=$TAS7" --out /tmp/goodboy-compare.json
```

0.3 安装时解开 GCC 工具，0.4.1 使用默认的压缩安装。后者会增加发布阶段的解包时间。三轮对局记录保留冻结时的版本标记 `0.4.1-dev`。正式发布去掉了版本标记中的 `-dev`，整理了文档和独立测试。对局使用的代码生成与运行库源码没有变化。每道计时题测量至少一秒，取后半程样本中位数。分组 Peak 按引擎的方法，先算每轮各组四题的几何平均，再取各组三轮中位数，最后取五组几何平均。单题胜数按每题三轮中位数比较。

### 发布复核

[发布记录](publish.log)中列出了独立源码包和校验文件。Dockerfile 使用 GitHub 根据固定提交生成的源码归档，其 SHA-256 为 `6bc8012218ed8bfd63c8a7f8c78929aa5b64b42e92195e916fdc3b54b457a197`。它与发布页的精简源码包有不同的目录前缀和附加研究工具。由公开源码重建的编译器、共享运行库和最终发布程序均与参测文件逐字节一致。参赛程序 SHA-256 为 `1a3bc0068063aa058deff315337ab48ce4c12a81f64a5b3723addb51a6d7a927`。

[空目录安装测试](ship.log)、[参赛程序和变更测试](final-host.log)、[语言消毒测试](checked-sanitize.log)及[参赛程序消毒测试](arena-sanitize.log)已完成。[上游仓库测试](upstream.log)共运行 69 项，60 项通过，9 项缺少本地站点或线上计分数据而跳过。[工作流核对](ci-check.log)和[官方审阅工具输出](entry-review.md)对应提交给主办方的目录。

本机复测编译和开发循环时，三个套件必须分别对应 0.3.0、冻结的 0.4.0-dev 和 0.4.1。变量 GOODBOY040 指前一版开发工具链。额外的 goodprev 目录来自冻结的 0.4.0-dev 研究包。下列命令使用新路径保存数据。

```sh
python3 -B tools/native41.py "$GOODBOY041" --out /tmp/cli-edits.json
python3 -B tools/loops41.py --upstream "$UPSTREAM" \
    --kits "goodbase=$GOODBOY03" "goodprev=$GOODBOY040" "goodboy=$GOODBOY041" \
    --out /tmp/loops41.json
python3 -B tools/loops41.py --read evidence/v41/loops41.json
python3 -B tools/cache41.py --read evidence/v41/cache41.csv
python3 -B tools/cache4_blind.py --out evidence/v41/cache41-fresh.json
```
