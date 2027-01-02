# discover 差分回归

在可写的当前目录运行，参数为已建好 kit 的 goodboy 绝对路径。只用 Python 3.11 标准库，临时目录自动清理。

```sh
nice -n 15 python3.11 -B diff.py /absolute/path/to/goodboy
nice -n 15 python3.11 -B diff.py /absolute/path/to/goodboy --release --seed 731 --count 64
```

每组分别编译自动发现、`--discovery=source`、去掉两处标注的普通函数。三组逐点比对 Python 独立预期，陷阱隔离进程并检查退出码、输出和错误。自动模式还核对快照 `--explain` 的验证点数及陷阱回退。失败退出 1，运行时差异打印函数和调用。用 `--count 0` 可仅跑 11 个定向用例。

覆盖嵌套遮蔽、分支退出后局部槽复用、else if、布尔短路、无符号回绕、位运算、动态移位、除余零、无用初始化式陷阱及 1 至 4 维。域内穷举，含 4096 点满盒。域外抽测单轴越界、31/32/33、高位和全轴最大值，未穷举。

| 快照实测 | 函数 | 优化验证 | 域内 | 域外 | 结果 |
|---|---:|---:|---:|---:|---|
| build 默认 | 27 | 23 | 4542 | 907 | PASS，1.29 秒 |
| release 种子 731 | 75 | 68 | 5232 | 2683 | PASS，1.53 秒 |

每组含 16 次预期陷阱输入，3 个函数因域内陷阱回退。未发现优化特有的运行差异。临时将生成 C 的首轴守卫改为 `<=` 时，工具检出 `lazy(7u,4u)` 返回 5 而预期 4，以及 `outer(4u)` 漏报除零。此改动仅用于自测。

## 共同编译问题

`xor.boy` 是种子 731 触发后缩减的例子。三种模式均 check 成功、build 退出 1。Clang 对 `2u ^ 32u` 发出 `-Wxor-used-as-pow`，快照的 `-Werror` 将其升级为错误。预期异或结果为 34。随机生成器将此类左字面量改写为加零，避免阻断其余测试。可单独重放。

```sh
nice -n 15 /absolute/path/to/goodboy check xor.boy
nice -n 15 /absolute/path/to/goodboy run xor.boy
```
