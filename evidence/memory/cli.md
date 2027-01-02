# 用 goodboy-memory 编译流式程序

在研究仓库根目录运行，使用 Python 3.10 及以上版本和本地 Goodboy 工具链。首次使用执行 `make -j1 kit`。工具自身无需联网。输出目录必须是新路径，编译与核对通过后才会出现。

## 从业务合同构建

`build` 接受和 `tools/goodboy-future` 相同的有序事件对合同。下面的例子在输入两个记录后查询一次，再撤销第二条。每行输入独立，程序还会在行末给出一次结果。

```sh
work=$(mktemp -d)
tools/goodboy-memory build tests/billing-undo.future "$work/billing"
printf '%s\n' '[{"region":0,"revision":0},{"region":1,"revision":1},"?","undo"]' |
  tools/goodboy-future run "$work/billing"
```

结果为 `[{"total": 151}, {"total": 0}]`。合同允许 `undo` 时，空历史上的撤销保持空历史。声明了 `observe total, length` 时，每次观察还会给出当前长度。

默认 `--orders 1` 使用自然顺序。可改用 `--orders 5` 试五种确定的消元顺序，按坐标数、非零项数和系数位数选择。选择过程没有对应用计时。整数变换的两个方向均在完整费率矩阵上核对。生成的程序还须通过空历史、所有单记录和有序记录对、流中查询，以及合同允许时的撤销与重放检查。

输出包括原样保存的 `source.future`、可阅读的 `program.boy`、可执行文件 `program` 与 `state.json`。后者的 `plan` 保存投影、增量、读出矩阵和各次尝试的代价。默认通过上面的 `goodboy-future run` 输入 JSON，无需手工编码记录。

## 从可信 Python 规格推断

`infer` 会在本机直接执行指定的 Python 文件及其导入项。只使用自己信任的文件。下面的规格统计相邻的 0 和 1 按此顺序出现的次数。

```sh
cat > "$work/pairs.py" <<'PY'
def make():
    def query(word):
        return sum(a == 0 and b == 1 for a, b in zip(word, word[1:]))
    def step(previous, symbol):
        return symbol, int(previous == 0 and symbol == 1)
    return 2, query, None, step
PY
tools/goodboy-memory infer "$work/pairs.py" "$work/pairs" --method tree --blocks
printf '01011\n\n' | "$work/pairs/program"
```

输出依次为 `2` 和 `0`。程序接收每行一个数字串，字符为从 `0` 开始的连续数字。每行从初态出发，输出十进制总分，按 32 位无符号整数回绕。空行有效。

`make()` 的前四个返回值依次为字母表大小 `k`（1 到 10）、整串查询函数 `query(tuple)`、可哈希初态 `start` 和独立参考函数 `step(state, symbol)`。空串得分必须为零。每步返回可哈希的新状态和整数分数增量。额外的返回值会被忽略。

| `--method` | 尝试的表示 |
| --- | --- |
| `finite`（默认） | 用后续观察区分有限控制状态 |
| `tree` | 只在需要区分的分支上增加观察，生成同类有限状态机 |
| `runs`、`min-runs` | 用重复单个字符的短串探查取最大值或最小值的延迟模型 |
| `delay`、`min-delay` | 根据反例补充观察，推断取最大值或最小值的延迟模型 |
| `upper`、`lower` | 用多寄存器分别表示加权候选的最大值或最小值 |

只有 `finite` 和 `tree` 支持 `--blocks`。此选项尝试合并多字符转移，逐个核对每种块从每个起始状态出发的结果。没有可用布局或共享版核对失败时，改为编译普通版，并将原因写入 `state.json` 的 `blocks.reason`。

推断结果必须通过与 `step` 的可达状态联合检查。工具还独立比对所有长度 0 到 4 的字串和一组较长字串上的 `query`、`step` 与编译结果。这些额外样例只检查两份 Python 定义在所测输入上的一致性。任意长度的证书以 `step` 为准。超出搜索预算或未能认证的模型不会发布。

`infer` 输出 `program.boy`、`program` 和 `state.json`。其中 `method` 记录请求的搜索方法，`fit` 记录模型、检查过程与可用的下界证据，`layout` 描述实际发射的程序。两条命令均记录输入、生成源码、前端及程序的 SHA-256，便于复核。运行 `python3 -B tools/remember/cli_smoke.py` 可在临时目录中重做轻量回归。
