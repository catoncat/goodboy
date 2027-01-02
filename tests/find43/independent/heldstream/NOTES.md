# 独立验收

在交付目录中运行，末尾参数换为待验收工具的绝对路径。

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B test.py /absolute/path/to/goodboy
```

每行输入一个十进制 u32 或单独的 `-`，每次编辑后输出当前总额。测试逐行核对追加、撤销、空撤销、回退后重写和重复事件。两种 release 模式共用确定性混合长流，独立枚举有序位置组合，按 u32 回绕。默认模式还检查解释输出及更深的历史，连续相同类别按组合数计重。小样本交叉核对两种 Python 算法。

快照复验可运行 `nice -n 15 python3 -B test.py /absolute/path/to/goodboy --snapshot`。此模式在临时副本中仅替换 main，逐次把当前数组交给原批量定义。三份程序的小样本和混合长流均已在快照上通过。新 watch 路径和对应批量开关留待独立验收。
