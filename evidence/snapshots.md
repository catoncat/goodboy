# snapshots 单项消融

2027-01-01，在 Apple M4 上的 Debian ARM64 虚拟机，用 `taskset -c 1` 固定一个虚拟 CPU。Racce 0.1.0 只编译该题，使用 `/kit/racce release` 的 GCC 后端。对手是 TAS 5.114.514 的完整参赛程序。以下为本地短测，不能代替官方 15 轮成绩。

保留的实现为每次插入复制搜索路径，未修改的子树继续共享，所有旧根保留到最后。每次插入前检查整条路径的容量，避免逐节点扩容检查。查询每组最多八个，在同一线程交替访问八条路径，使处理器可以同时等待多次访存。每个查询仍从指定历史版本的根开始，结果按原序折叠。

官方 `engine/clock.c` 循环发送 24 个规模为 10,000 的输入，每轮至少 0.30 秒，取后半段响应时间中位数。四轮依次为正序、逆序、正序、逆序。耗时单位为毫秒，峰值为进程最大 RSS 的中位数，未减启动基线。每次响应均与[官方答案](https://compilerbench.github.io/leaderboards/data/numbers.json)逐条比对。

| 实现 | 轮 1 | 轮 2 | 轮 3 | 轮 4 | 中位数 | 峰值 MiB | 源码 tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 原版 | 1.8870 | 1.9126 | 1.8993 | 1.9796 | 1.9059 | 2.064 | 395 |
| TAS | 1.4608 | 1.4613 | 1.4745 | 1.4402 | 1.4611 | 1.375 | — |
| **保留版** | 1.0455 | 1.0446 | 1.0237 | 1.0419 | **1.0432** | 2.250 | 480 |

保留版耗时比原版少 45.3%，比 TAS 少 28.6%。代价是相对原版多 85 个 tokens，占用的峰值内存增加约 0.19 MiB。tokens 按官方 `engine.code.tokens(bare(path))` 计算。

初筛采用两轮正反序，各至少 0.12 秒。只预留空间为 1.9008 ms，改用请求级内存池为 1.7598 ms。预留空间并交替查询为 1.2067 ms。再用每条路径一次的容量检查，普通分配器为 1.1694 ms，请求级内存池为 1.0329 ms。另一个版本将复制路径的下一条边隐含在连续下标中，每节点从 12 字节减到 8 字节，进程峰值降至 1.500 MiB，但耗时升至 1.2851 ms，源码增至 593 tokens，未采用。

额外用官方 `engine.oracle.answer` 比对 152 个输入。Linux 上的开发版 TinyCC 和发布版 GCC 均通过。macOS Clang ASan、UBSan 也通过这 152 个输入和 24 个正式规模输入。旧版把键 0 误认为查找结束的标记，例如 `snapshots 2110910666 1` 返回 `00000000`。保留版先访问根节点，正确返回 `000c9c2a`。

以下代码可生成这 152 个额外输入。将官方仓库加入 `PYTHONPATH` 后运行，输出可直接供 `app --test` 使用。

```python
import random
from engine import oracle

rng = random.Random(19013)
sizes = [0, 1, 2, 3, 4, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 100, 321, 647, 1024, 4095, 4096, 4097]
cases = [(s, n) for s in (0, 1, 4294967295) for n in sizes]
cases.extend((rng.getrandbits(32), rng.randrange(256)) for _ in range(70))
cases.extend((rng.getrandbits(32), 10000) for _ in range(6))
cases.extend((rng.getrandbits(32), n) for n in (20000, 32768, 70000))
cases.append((2110910666, 1))
for seed, n in cases:
    q = f"snapshots {seed} {n}"
    print(q, "0x" + oracle.answer(q))
```

同环境下可从仓库根目录复测保留版。

```sh
mkdir -p build/snapshots
/kit/racce release build/snapshots/app fighters/racce/jobs/aux.ra fighters/racce/jobs/snapshots.ra
python3 -c 'for i in range(24): print("snapshots", 2774813107 + i * 7919, 10000)' > build/snapshots/questions
taskset -c 1 /fast/clock build/snapshots/questions .30 24 30 build/snapshots/errors -- build/snapshots/app
```

原版 SHA-256 为 `182931195880cceda778b098aec2b378ca0e66c2e5dbab82aae11d3f540646db`，保留版为 `df0667bb252de21a01ecd9122d46e84cfe2247dc20b99dfae02ac4982def53ca`。
