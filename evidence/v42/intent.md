# 如果只写业务规则，Goodboy 还能自己找到算法吗？

**这是一条独立的语言实验线，未改动已发布的 Goodboy 0.4.2 或 CompilerBench 参赛程序。** 原型把事件种类、先后关系和输出时机写在源程序中。前端能从这些信息推出哪些运算可延后、哪些必须按顺序完成。它在本机生成普通 Goodboy 源码和独立程序，不需要模型服务。

先看冻结后才交给工具的[印刷厂订单程序](../../tests/heldout.intent)。四台机器分别按订单顺序开工。前一单占用机器的每一分钟都会让后续同机客户获得等待补偿，费率取决于服务等级。

```text
stream orders(press: 1..4, minutes: 2..6, tier: 1..3)
let rate = 5 * b.tier * (b.tier + 1) // 2
let penalty = 4 * gap(a.tier, b.tier) if a.tier < b.tier else 0
let delay = a.minutes * (rate + penalty)
let credit = delay if a.press == b.press else 0
total = sum credit for a,b in orders where a before b
```

作者没有定义队列、位布局、累积量、表或循环。编译器数出 4 × 5 × 3 = 60 种记录，验证 3,600 种有序对。工具将数学关系分解为 12 个累积量，针对每份新订单读取这些量并只更新其中一个。下面是[实际生成的程序](intent-generated.boy)的更新部分。表的内容由离线程序从业务规则生成。

```goodboy
each i in 12u { paid = paid + state[i] * p0[x * 12u + i]; }
state[p1[x]] = state[p1[x]] + p2[x];
```

[整程序盲测](intent-blind.log)中，六批订单合在一个进程，配对 CPU 速度比为 **1.230×，10/10 轮快于逐类统计**。同一程序在少量请求上没有明显优势。搜索构建耗时约 3.31 秒，直接生成逐类统计版本为 1.06 秒。

[下一轮实验](future.md)将可用操作和可见结果写进源程序，让工具直接推导哪些历史可以合并。

## 从意图到结果

从研究包根目录运行。构建命令需要一个尚不存在的输出目录，结果可以反复运行。

```sh
make -s kit
tools/goodboy-intent build tests/heldout.intent build/press-demo
printf '%s\n' '[{"press":1,"minutes":2,"tier":1},{"press":1,"minutes":3,"tier":1}]' | tools/goodboy-intent run build/press-demo
```

这两单得到 10。颠倒顺序得到 15。换成不同机器得到 0。相同订单连续出现两次仍然是两个事件。把字段值排序或先去重会改变答案。

- [命令行工具](../../tools/goodboy-intent)读取每行一个 JSON 数组。每个对象必须恰好具有声明的字段，值为范围内的整数。命令生成 `source.intent`、`program.boy`、原生程序 `program` 和 `proof.json`。最后一份文件记录检查结果和候选数据，并非对任意程序的形式化证明。
- [前端](../../tools/intent42/front.py)只接受纯表达式。它借用 Python 表达式解析器，逐节点建立自己的计算结构。没有执行用户的 Python 代码。允许非负整数、字段、局部绑定、加减乘、整除、余数、二元 min、max 和 gap、单次比较与条件表达式。gap 是绝对差。未选中的条件分支不求值。
- 记录字段用闭区间定义，依声明顺序按混合进制编码，首字段变化最快。内部线路复用 64 种码的搜索器。超出真实记录数的码在综合阶段映射回合法记录，成品输入会拒绝这些码。每种合法组合都要验证中间值在 u32 范围、除数非零，每项贡献至多 65,535。累计值按 2³² 回绕。
- [编译器](../../tools/intent42/compiler.py)支持单事件求和、严格先后关系的双事件求和。后者必须显式指定谁在前。绑定的是发生次数，不能把相同值的两次出现合并为一次。顺序由 before 确定，可与变量声明次序相反。
- total 只观察最终总额。running 要求在每个事件后立即给出累计值。编译器为 running 排除依赖末尾结算的候选，保留逐类统计、可在线更新的分解与单事件映射。[逐笔付款](../../tests/cash.intent)只用单个事件，输入 3 件减 2、1 件减 1，按每件 12 计价，前缀结果为 [34, 45]。

输出包内的程序直接接受每行一个事件流，编码为字节 48 加记录码。total 每行输出一个十进制结果。running 逐项换行，单独一行的点表示流结束。JSON 外层驱动按请求启动程序，使用时更方便。计时比较的是相同二进制输入协议下的完整进程，包含启动、读入、计算和输出，不含 Python 的 JSON 转换及重复启动成本。

## 三种不同的作者责任

第一种写法要求作者明确遍历过去的每次发生，处理顺序和数值编码。第二种只保留旧 Goodboy 函数，调用者在语言之外告诉发现工具要遍历哪种有序对，指定编码和定义域。第三种把这些事实放进语言，显式表达哪些输出必须保留。为分离语言的影响，三种写法复用同一后端和同一组候选算法。

以相同的发票需求为例，第一种写法的核心如下。源事件已编码，每个数组位置代表一次登记。

```goodboy
each j in len(line) {
    let x = line[j] - 48u;
    each i in j { paid = paid + charge(line[i] - 48u, x); }
}
```

第二种写法复用[原有函数](invoice-original.boy)。作者显式拆出格式、地区和等级。例如 `(a >> 2u) & 3u` 表示地区。完整函数有 549 个字符。[第三种写法](../../tests/invoice.intent)有 424 个字符，包含记录类型、业务规则和聚合语义。无线电程序从[旧函数](radio-original.boy)的 570 个字符变为[新源码](../../tests/radio.intent)的 394 个字符。这个字符对照没有计入旧写法的外部约定，也没有测量真实学习时间。

```text
stream invoice(revision: 0..3, country: 0..3, tier: 1..4)
let testing = 40 + 9 * a.tier * b.tier
let steps = gap(a.revision, b.revision)
let upgrade = 30 * a.tier * steps if a.revision < b.revision else 0
let legacy = 9 * b.tier * steps if a.revision > b.revision else 0
let border = 36 * (a.tier + b.tier) if a.country != b.country else 0
total = sum testing + upgrade + legacy + border for a,b in invoice where a before b
```

**什么假设被推翻了？** 发票记录码 0 和 1 的两个顺序分别收费 79、58，无线电中同一对记录的两种顺序分别得分 119、544。只声明一个无序集合并不足以描述这些需求。进一步把发票的 total 改为 running 时，之前获选的末尾结算不能合法输出每一步余额。语言保留可观察的顺序，内部仍能重排不可见的计算。

## 实测

[开发对照](intent-freeze.json)使用发票和无线电。[机制与独立程序摘要](intent.sha256)在首次盲测前写入。随后独立加载[印刷厂程序与 Python 裁判](../../tools/intent42/sealed_case.py)，不按结果重选算法。[盲测记录](intent-blind.json)保留了源码、生成结果、候选、选择过程、编译记录及逐轮进程读数。

| 需求 | 实现 | 构建墙钟 s | 程序字节 | 进程 CPU μs | 墙钟 μs | 峰值 RSS KiB | 对逐类统计的 CPU 速度比 |
|---|---|---:|---:|---:|---:|---:|---:|
| 发票 | 逐类统计 | 0.965 | 74,480 | 7,760 | 8,770 | 2,160 | 1.000× |
| 发票 | 旧函数加搜索 | 3.127 | 91,008 | 6,936 | 8,045 | 2,176 | 1.122× |
| 发票 | 新语义加搜索 | 2.882 | 91,008 | 6,897 | 8,008 | 2,176 | 1.118× |
| 无线电 | 逐类统计 | 1.070 | 74,480 | 7,880 | 9,106 | 2,160 | 1.000× |
| 无线电 | 旧函数加搜索 | 2.839 | 91,024 | 7,120 | 8,338 | 2,192 | 1.101× |
| 无线电 | 新语义加搜索 | 2.927 | 91,024 | 7,055 | 8,279 | 2,192 | 1.113× |
| 印刷厂 | 逐类统计 | 1.063 | 74,496 | 8,384 | 9,856 | 2,160 | 1.000× |
| 印刷厂 | 新语义加搜索 | 3.309 | 74,496 | 6,717 | 8,031 | 2,176 | 1.230× |

每个构建从解析开始计时，包含枚举验证、调用工具链、候选测试与选择。旧函数对照同样运行新语义检查，以核对两种写法完全一致。这里的构建时间不能当作常规 goodboy release 所需的时间。新旧写法的入选程序在发票和无线电上都采用延后结算，二进制摘要不同。两者直接配对的新写法速度比分别为 1.0075×、1.0054×，未显示有实用意义的差别。选择算法带来的收益可以迁移到旧写法。语言本身带来的是无需手工编码和能够检查行为的声明。

- 两个开发程序分别穷举了 4,096 对，印刷厂为 3,600 对。每份候选还检查空输入、所有单个输入和四段多项流。应答与各应用独立提供的 Python 规则交叉验证。running 也对照完整前缀。12 个静态错误和 6 个无效记录被拒绝，未选择的零除分支正常跳过。
- 构建选择使用三批本机生成的合法记录，每候选 6 轮。测试另用 6 批数据，长度为 9,113 至 97,153，按 10 轮随机顺序和反向顺序配对。速度比为同轮 CPU 用时之比的中位数。表中的耗时是各自中位数。Mac ARM64，本机单进程执行。
- 逐对解释版本只在 9 个短请求组成的输入上计时，最长 848 项。它在发票、无线电和印刷厂程序上的 CPU 中位数分别为 1,436、1,360 和 1,312 μs。避免在接近十万项的输入上实际运行平方量级的循环。不能把短测与长测直接相除。
- 另外两个强约束仍是人为给定的。当前前端仅接受一个有限记录流及一个一元或二元聚合，最多 64 种记录。发现工具覆盖的计算结构也有限。它没有替换 Goodboy 的通用前端，没有支持任意副作用或无限定义域，也没有将模型的权重或内部状态导出。

## 复验

```sh
make -s kit
shasum -a 256 -c evidence/v42/intent.sha256
python3 -B tools/intent42/study.py report evidence/v42/intent-freeze.json
python3 -B tools/intent42/study.py report evidence/v42/intent-blind.json
lab=$(mktemp -d)
python3 -B tools/intent42/study.py freeze "$lab/train.json"
python3 -B tools/intent42/study.py test "$lab/test.json" evidence/v42/intent-freeze.json
```

最后一步用归档冻结摘要恢复相同测试输入。重新构建和计时可能选择不同的胜者。源码入口见[语法和解释器](../../tools/intent42/front.py)、[生成与校验](../../tools/intent42/compiler.py)、[对照实验](../../tools/intent42/study.py)与[离线搜索机制](offline.md)。
