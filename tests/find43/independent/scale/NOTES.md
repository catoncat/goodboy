# first 端到端对照

在本目录运行，第二个参数须为新目录。使用支持 `first` 的 Goodboy，Python 3.9+，无第三方包。

```sh
nice -n 15 python3 -B measure.py /absolute/path/to/goodboy results
# 旧 stage 快照只用于验证测量流程
nice -n 15 python3 -B measure.py /absolute/path/to/goodboy smoke --manual
```

- 装箱求最少箱数，公交求符合相位的最早发车分钟，递增储蓄求达标月份。每项覆盖 2,048 个域内点，分别用向上取整、模差、整数平方根逐项核对，再测域外有解和无解。正式模式另存两种编译模式拒绝无解与除零的诊断，反例均应为 `x=3`。脚本检查拒绝及非空诊断，具体反例文字可查 `*.stderr`。
- 两种模式使用同一源码和 release。每项交替编译两对，记录编译耗时、可执行文件字节数，单独留存 `--explain`。运行用固定种子打乱全域，另测小订单、早班和低目标等容易提前命中的输入。每组预热一对，随后按 AB、BA 交替六对，计时覆盖进程启动、标准输入、计算、输出及退出。
- 从标准输入读取一行数字，参数为记录数和轮数。零轮逐项打印，正轮按位置加权求和，以累计结果改变下一轮起点并输出校验值。Python 用旋转和递推核对每次计时结果。重放示例为 `results/transit.source 2048 384 < results/transit.full.in`。
- `report.json` 含原始纳秒、顺序、配对比值中位数及范围。比值为 source / default，低于 1 表示默认较慢。保留所有慢例和未优化项。短任务受启动噪声影响，结合原始样本和解释日志判断。两次编译仅作开销参考。
