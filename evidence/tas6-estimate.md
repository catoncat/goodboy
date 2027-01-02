# TAS 6.114.514 单轮数据与离线推演

2027-01-01，[PR #44](https://github.com/CompilerBench/leaderboards/pull/44) 的[官方任务](https://github.com/CompilerBench/leaderboards/actions/runs/53098878917/job/164427062807)在 4 核 Neoverse-N2 上运行一轮，480 个答案正确。读取了 [numbers-tas 中的 tas.json](https://github.com/CompilerBench/leaderboards/actions/runs/53098878917/artifacts/18384798725)。原始 JSON 的 SHA-256、出处和计分分项见[摘要](tas6-summary.json)。分组依次为数值、数据、对象、文本工具、库。原始文件包含与本地旧对局相同的规则摘要及标准答案。

| 指标 | [TAS v5 榜单快照](field.json)，15 轮 | TAS v6 PR，1 轮 |
|---|---:|---:|
| 源码 tokens / gzip 比 / 变更 tokens | 11,550 / 3.682 / 594 | 10,131 / 3.491 / 486 |
| 开发循环 | 845.922 ms | 840.923 ms |
| 启动时间 / 常驻内存 | 0.345 ms / 0.5 MiB | 0.310 ms / 0.5 MiB |
| 峰值耗时几何平均 | 1.7400 ms | 1.5596 ms |
| 额外内存几何平均 | 1.025 MiB | 1.028 MiB |
| 部署 / 开发磁盘占用 | 0.665 / 1.511 MiB | 0.658 / 1.547 MiB |

## 推演

保留 [Racce 的历史三轮记录](optimized.json)和[磁盘差额](disk-optimized.txt)，按该记录实际对手 TAS v5 校准候选成绩。固定该估算，用 v6 单轮分项替换 33 种语言快照中的 TAS，再加入候选语言并重算全榜权重。**表中分数均为推演，未使用 Goodboy 的 PR 实测数据。**

| 对手 | 候选榜分 | TAS 榜分 | 差额 | 候选单挑得分 |
|---|---:|---:|---:|---:|
| TAS v5 | 82.143 | 79.934 | +2.209 | 53.567 |
| TAS v6 | 82.108 | 80.777 | +1.332 | 52.418 |

差额缩小约 0.88 分。各次运行时间、机器及样本量不同，单轮数据无法证明稳定胜负。脚本会先复现 33 种语言的快照排名和一位小数榜分。只传入 Goodboy 的原始 PR JSON 时，直接使用其六项数据，跳过历史估算。两个 PR 即使使用同型号 CPU，也没有在同一轮配对测试。

## 复验

在仓库根目录执行第一条即可离线复现上表。其余命令使用从官方计时产物解出的 JSON。任意一个输入都可以用 `-` 从标准输入读取。原始产物可能到期。

```sh
python3 -B tools/next_tas.py
python3 -B tools/next_tas.py --tas /path/to/tas.json
python3 -B tools/next_tas.py --goodboy /path/to/goodboy.json
python3 -B tools/next_tas.py --tas /path/to/tas.json --goodboy /path/to/goodboy.json
```
