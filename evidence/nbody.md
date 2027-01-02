# nbody 单项消融

2027-01-01，Apple M4 上的 Debian 13 ARM64 虚拟机。Racce 0.1.0 仅编译这一题，使用 `/kit/racce release` 的 GCC 后端，`-O3 -mtune=neoverse-n2 -ffp-contract=off -fno-math-errno`。TAS 5.114.514 使用完整参赛程序。均为单线程，未锁频或绑核。完整程序的旧测量见 [arm-fight.json](arm-fight.json)。

每轮使用 CompilerBench 的 `engine/clock.c` 发送 24 道 20,000 步问题，循环至少 0.125 秒，取后半样本耗时中位数。四轮依次正序、逆序、正序、逆序。单位为微秒，源码 token 数按对应单文件的 `engine.code.tokens(bare(path))` 计算。

| 实现 | 第 1 轮 | 第 2 轮 | 第 3 轮 | 第 4 轮 | 中位数 | tokens |
|---|---:|---:|---:|---:|---:|---:|
| 原版，三分量数组及嵌套循环 | 1432.77 | 1345.88 | 1338.38 | 1335.79 | 1342.13 | 535 |
| **保留，三轴分别存放，局部累加速度** | 716.33 | 706.79 | 706.71 | 1342.71 | 711.56 | 568 |
| 显式展开十对和三轴 | 713.42 | 693.27 | 708.54 | 695.56 | 702.05 | 659 |
| 显式展开十对，三分量数组 | 694.12 | 700.02 | 712.00 | 770.40 | 706.01 | 629 |
| TAS | 718.38 | 723.58 | 727.75 | 723.67 | 723.62 | — |

保留版比原版快约 1.89 倍。展开十对再省约 1.3% 时间，增加 91 tokens。保留版第四轮抖动明显，这次短测无法判定与 TAS 的稳定胜负。仍按原顺序计算全部十对相互作用、三维速度与位置，未使用近似倒平方根。

保留版与两种展开版均通过 GCC 和 TinyCC 测试。每个程序的 24 个[官方完整输入答案](https://compilerbench.github.io/leaderboards/data/numbers.json)和 56 个额外答案逐位一致。额外答案取自官方 `engine.oracle.nbody`，种子取 0、1、9、2026、2³²−1、2³¹、991234018，步数取 0、1、2、3、10、101、333、2573 的笛卡尔积。

在具备 Racce 工具链和官方计时器的 Linux ARM64 环境复测保留版，可从仓库根目录运行以下命令。

```sh
mkdir -p build/nbody
/kit/racce release build/nbody/app fighters/racce/jobs/aux.ra fighters/racce/jobs/nbody.ra
python3 -c 'for i in range(24): print("nbody", 2774813107 + i * 7919, 20000)' > build/nbody/questions
/fast/clock build/nbody/questions .125 24 10 build/nbody/errors -- build/nbody/app
```

原版源码 SHA-256 为 `d6fd87a8f73b98c57aa785b275064c96c737388b4ff44846a6735a2b31c8290a`，保留版为 `de35e537600707dd39482602c32465b364bb63831f4625557c66438cb1bd8345`。
