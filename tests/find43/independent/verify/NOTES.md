# Goodboy 端到端基准

在本目录运行，传入 goodboy 的绝对路径和一个尚不存在的输出目录。

```sh
nice -n 15 python3 -B bench.py /absolute/path/to/goodboy run-01
nice -n 15 python3 -B bench.py /absolute/path/to/old/goodboy smoke-01 --snapshot
```

默认以同一份标注源码执行 `goodboy release OUT [--discovery=source] APP.boy`。每个模式编译一次，串行预热一次，再交替各测五次。新目录的 `results.json` 记录编译墙钟毫秒、可执行文件字节数、各次运行耗时和中位数。speedup 为 source 中位数除以默认版中位数，两个 extra 字段为默认版减 source。编译耗时包含链接，单次编译容易受缓存影响。

水费阶梯计价、公交分时票价和 RGB444 调色板转换分别有 4096、1440、4096 个域内点。固定种子混排全域和越界样本，含各轴上界、极大值。程序从标准输入读取行数与各行参数，命令行传轮数。零轮逐行输出，两个模式分别与 Python 独立公式逐点比较。正轮重复调用约 1600 万次，按顺序滚动累加，Python 按整批递推核对每次摘要。计时含进程启动、读入和输出，不含 Python 生成及核验。

快照缺少新语法。`--snapshot` 显式去掉标注，实测见 [snapshot.json](snapshot.json)。另用临时适配器让两条命令都编译去标注版本，配对流程通过。把域外水费单价从 19 改为 18 时逐点检查报错。尚无真实 discovery 加速数据。

本次快照自测用单线程 make 构建 kit，前端及库使用 -O0，应用使用 release 的 -O3。
