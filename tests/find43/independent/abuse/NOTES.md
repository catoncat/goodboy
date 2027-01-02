# Goodboy 对抗检查

在可写目录运行，替换脚本和驱动路径。退出 0 表示通过，1 表示检查失败，2 表示参数或执行环境错误。

```sh
nice -n 15 python3.11 -B outputs/adversary.py /path/to/goodboy --plain
nice -n 15 python3.11 -B outputs/adversary.py /path/to/goodboy
nice -n 15 python3.11 -B outputs/adversary.py /path/to/goodboy --case divfirst
```

单文件内置 15 个程序和独立 Python 判据。遍历 9,497 个域内点，另测 103 个域外点，覆盖短路、12 层遮蔽、优先级、回绕、逐轴越界、稀有反例、未使用绑定和双陷阱。固定种子的 256 叶决策树给搜索失败后的回退施压，未证明不存在更短表达式。

默认分别检查发现模式和 `--discovery=source`，包括 check、build、release、emit、run 和 37 个非法声明或函数体。正常输入批量比较，陷阱逐进程要求退出 2、空标准输出和准确的首个运行时错误。拒绝只在 check 阶段计数。默认 emit 检查 `--explain` 有诊断并显示节选，未自动判定解释真实性或是否实际放弃优化。单例用 `--case` 隔离，省略非法用例。

## 实测记录

原始快照去标注模式 `--plain` 通过。build、release 各通过 9,565 个返回值和 35 个陷阱，run 通过全部正常值，check 拒绝 10 个普通语法或类型错误，emit 成功。两次故意改错均被捕获，`shadow(1,0)` 把异或改为或得到 11，预期 10。`divfirst(0,1)` 交换操作数后先报移位错误，预期除零。

原版会拒绝带 discover 的声明。未取得扩展编译器，带标注的两种模式和新增的 27 个拒绝用例尚未实测。
