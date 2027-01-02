# Goodboy 0.4.3-dev 语言说明

Goodboy 可以编译普通命令行程序，也能生成持续处理请求的可执行文件。编译器自行解析带类型的源文件，解析名字、检查类型和求值顺序，再把检查过的操作翻译成 C11。普通程序和任务使用同一种语法。

## 写一个程序

```text
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        print(show(len(line)) + " bytes");
    }
}
```

保存为 `bytes.boy`。在源码目录运行以下命令。第一条输入有三个字节，第二条是空行。

```sh
make -j2 kit
build/goodboy check bytes.boy
printf 'dog\n\n' | build/goodboy run bytes.boy
build/goodboy release build/bytes bytes.boy
```

一个程序只能有一个普通入口 `fn main()` 或 `fn main() -> int`。前者正常结束时返回 0，后者的返回值用作进程退出码。也可以定义一组有名字的任务入口。两种入口不能混用。源文件按命令行列出，带类型的函数和记录先统一登记再检查，因此可以跨文件互相调用，无需手写前置声明。

| 可以直接运行的例子 | 用到的能力 |
|---|---|
| [计算器](examples/calc.boy) | 递归下降解析、记录返回值、算术优先级与错误恢复 |
| [按行统计](examples/tally.boy) | 标准输入、短路求值、按字节遍历 |
| [账单](examples/ledger.boy)和[计算函数](examples/ledger_lib.boy) | 跨文件函数、记录数组、整数和金额格式化 |
| [排名](examples/standings.boy) | 命令行参数、稳定排序、相同分数保留输入顺序 |
| [进制转换](examples/numeral.boy) | 带乘子的整数归约 |
| [包裹计费](examples/parcels.boy) | 用同一个批量函数处理追加、查询和撤销 |

```sh
printf '2 + 3 * (9 - 4)\n1 / 0\n2 + 2\n' | build/goodboy run examples/calc.boy
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- 'green tea' 125 3 cake 405 2
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
build/goodboy run examples/numeral.boy -- 2 110101
```

## 知道多少，才能行动

`decide` 声明一个只根据当前证据选择下一步的函数。作者给出事实、询问成本和各动作允许发生的条件。编译器枚举仍可能成立的情况，构造不同预算下的询问方案。程序调用时只需查表。

```text
decide counter {
    fact free;
    fact spare;
    fact accepts;
    ask accepts cost 1;
    ask free cost 1;
    act loaf when free;
    act roll when spare && accepts;
    act hold when !free && (!spare || !accepts);
}
```

这里的 `free` 表示没有未解除的预订，`spare` 表示还有替代商品，`accepts` 表示顾客愿意换。没有人告诉编译器先打电话还是先问顾客。

```text
fn main() {
    print(counter(0u,2u,0u,2u));  // ?accepts
    print(counter(0u,2u,1u,1u));  // ?free
    print(counter(2u,2u,1u,0u));  // loaf
    print(counter(3u,2u,1u,1u));  // ?
}
```

每个事实按声明顺序提供一个 `u32`，最后一个 `u32` 是剩余预算。返回 `str`。程序自己向合适的当事人取得答案，扣掉实际付出的成本，带着更新后的信息再次调用。声明本身不接触私有状态、执行交易、读取设备或调用模型。

| 参数值 | 意义 |
|---|---|
| `0u` | 未知，若有 `ask` 且付得起便可以问 |
| `1u` | 已知为假 |
| `2u` | 已知为真 |
| `3u` | 未知，这次无法询问，真假都须考虑 |

- 当所有仍可能成立的情况都允许某个动作时，返回第一个这样的动作名。如果未能确定行动，`?名称` 表示建议询问，单独的 `?` 表示没有能改善结果的可用问题或输入事实越界。
- 先写 1 至 6 个 `fact`，再写询问和 1 至 12 个动作。每个事实至多一条 `ask`，成本为 1 到 15 的整数字面量。条件可使用事实名、`true`、`false`、`!`、`&&`、`||` 和括号。预算超过 15 按 15 处理。
- 编译器给每种未知取值组合相同的权重。优先让最多的情况最终能作出有依据的行动，其次让所有情况的询问总成本最低，仍同分按 `ask` 声明顺序取第一项。完全不问也是候选。部分分支可以停在 `?`。用 `build/goodboy check --explain` 查看状态数和表大小。
- 可信的事实和完备的行动条件由作者负责。相关事实、错误答复、动态库存与不同人的利益没有自动纳入证明。即使选中了正确的询问，现场仍可能联系不上当事人。实际执行者需要重新检查条件。

[天文台程序](examples/observatory.boy)可以独立运行。它把同一机制用于安排望远镜，而不依赖任何小镇代码。运行 `make decide-test` 可核对声明、生成的程序和独立判定。参见[测量与边界](tests/decide43/README.md)。

## 类型与控制流

```text
struct Row { name: str, price: int, quantity: int }

fn total(rows: [Row]) -> int {
    var amount = 0;
    each i in len(rows) {
        amount = amount + rows[i].price * rows[i].quantity;
    }
    return amount;
}

fn main() {
    let rows = new Row[2u];
    rows[0u] = Row("tea", 125, 3);
    rows[1u] = Row("cake", 405, 2);
    print(show(total(rows)));
}
```

- `int` 是有符号 64 位整数，`u32` 是无符号 32 位整数。十进制整数字面量默认为 `int`，后缀 `u` 表示 `u32`。转换必须显式写为 `int(x)` 或 `u32(x)`。转换到无符号整数保留低 32 位。加减乘按位宽回绕，整数除法向零截断，最小负数除以负一回绕。除零会终止程序。左右移只接受两个 `u32`，移位量必须小于 32。
- `f64` 是双精度浮点数。十进制字面量如 `0.125`、`42.0`，小数点两侧都要有数字，目前不接受指数后缀。支持四则运算、负号、比较、`abs`、`sqrt` 和 `acos`。用 `f64(n)` 转换整数。浮点转整数在截断前检查范围，转 `u32` 要求值在 [0, 2³²) 内，转 `int` 要求值在 [−2⁶³, 2⁶³) 内。非有限值不能转成整数。
- `bool` 的值为 `true` 或 `false`。条件必须为布尔值。逻辑运算 `&&`、`||` 短路。算术、比较、位运算和逻辑运算的优先级与 C 一致。参数及操作数按从左到右求值，赋值先确定目标位置，再求右值。
- `str` 是不可变字节串，支持 `+`、`==` 和 `!=`。下标返回 `u32` 字节值。双引号中可写 UTF-8、反斜杠、引号、换行、回车、制表和空字节转义。长度与切片均按字节计算。
- `struct` 定义记录，按声明顺序传入每个字段构造值，赋值时按值复制。直接递归的无限大小记录会被拒绝，可以通过数组间接递归。
- `new T[n]` 分配固定长度、元素清零的数组，类型为 `[T]`，长度和下标均为 `u32`。数组复制时共享元素。经参数、记录和别名的访问同样检查边界，越界终止。可以用 `new [int][n]` 分配数组的数组。
- `let x = ...;` 固定一个绑定，`var x: int = ...;` 可以重新赋值。两者都要求初始化，类型标注可省略。固定数组绑定仍允许写入元素。函数参数是可重新赋值的局部副本。块引入作用域，内层可遮蔽外层。名字使用 ASCII 字母、数字、下划线，不以数字开头，最多 95 字节。
- `if`、`else if`、`else` 和 `while` 使用花括号。`each i in n` 只求一次上限，`i` 是从零开始、小于上限的只读 `u32`。支持 `break`、`continue`、递归和 `return`。有返回值的函数需要能静态确认所有路径都返回，循环后可能需要显式返回语句。单行注释用 `//`，块注释用 `/* … */`。

### 方法调用和缓冲区

`s.observe(x)` 等价于 `observe(s, x)`。接收者只求值一次，先于其他实参。编译器使用普通函数的名字和签名检查调用。记录仍按值传递。下面的 `before` 在追加和扩容之后仍只包含一个字节。

```text
fn main() {
    let b = buffer(1u);
    b.append_byte(65u);
    let before = b.contents();
    b.append_text("BCD");
    print(before);
    print(b.contents());
}
```

[统计示例](examples/summary.boy)把这些特性用在同一个程序里。运行 `build/goodboy run examples/summary.boy -- 2 4 4 4 5 5 7 9`，输出 `mean 5, stddev 2`。

## 输入输出和数据处理

| 函数 | 约定 |
|---|---|
| `argc()`、`arg(i)` | 参数个数与第 i 个参数，不含程序名 |
| `read_line()`、`eof()` | 去掉 LF 或 CRLF，保留内嵌零字节。最后一行可以没有换行。一次读取未取得任何一行时 `eof()` 才为真 |
| `print(s)`、`write(s)` | 写一个字符串，前者追加换行并刷新 |
| `len(x)`、`slice(s, a, b)` | 返回字符串字节数或数组长度，切片使用左闭右开区间 |
| `parse(s)`、`show(n)` | 前者严格解析有符号 64 位十进制整数。后者格式化整数或双精度数，浮点最多保留 17 位有效数字 |
| `byte(s, i)`、`chr(n)` | 读取一个字节、从 0 至 255 的值构造单字节串。零字节也合法 |
| `buffer(n)`、`contents(b)` | 预留初始容量，可增长。读取当前的不可变前缀 |
| `trailing_zeros(x: u32) -> u32` | 从最低位起连续的零位数。`trailing_zeros(0u)` 返回 32 |
| `append_byte`、`append_text`、`append_number` | 向首个参数 `Buffer` 追加字节、字符串或十进制 `u32` |
| `temp_file()`、`file_write(f, s)`、`file_rewind(f)` | 打开临时文件、写入字节串、回到开头读取 |
| `file_read_line(f)`、`file_eof(f)`、`file_close(f)` | 逐行读、检查文件结尾、关闭文件。所有别名共享打开状态 |

受检标准库还提供[矩阵和网格](compiler/bind_numbers.h)、[集合和队列](compiler/bind_data.h)、[JSON 和文本](compiler/bind_text.h)、[编解码、大整数、日期与文件](compiler/bind_library.h)。签名表中的 `GB_BIND` 依次给出源语言名字、原生符号、返回类型、内存行为、参数个数、参数类型。`GB_ARRAY(TY_U32)` 表示 `[u32]`。句柄赋值会共享对象。未初始化或已关闭的句柄在使用时会触发运行时错误。

## 逐个读取数字和符号

`scanner(s)` 在字符串或切片上创建一个 `Scanner`，初始位置为 0。把它传给函数或赋给另一个变量时，两者共享读取位置。要从头再读一次，可以对同一个字符串重新调用 `scanner(s)`。

`next_token()` 和 `next_symbol()` 都会跳过 ASCII 空白（字节 9 至 13 及 32），读到末尾时返回 `257u`。前者把连续的十进制数字读成一个标记，返回 `256u`，其余情况只读一个字节并返回字节值。后者每次只读一个非空白字节，即使它是数字。零字节是普通数据。`token_value()` 保留最近一次读到的十进制数，按 `u32` 回绕，初值为零。`offset()` 返回已经读过的字节数，包含跳过的空白。

```text
fn main() {
    let s = scanner("12 + 7");
    if s.next_token() == 256u { print(show(s.token_value())); }  // 12
    print(chr(s.next_symbol()));                                // +
    print(show(s.offset()));                                    // 4
}
```

## 已知长度的字节串

当结果长度已知时，可用 `bytes` 创建字符串。编译器先对长度求值一次，并为最终字符串分配空间。之后按索引从小到大执行，`yield` 必须给出一个 `u32`，大于 255 会触发运行时错误。零长度时不执行循环体。结果在语句完成后才绑定，在后续代码里具有 `str` 类型。

```text
fn reverse_bytes(s: str) -> str {
    bytes out by i in len(s) { yield s[len(s) - 1u - i]; }
    return out;
}
```

上面的例子按字节倒序，适合二进制数据。[另一个完整例子](examples/upper.boy)只把 ASCII 小写字母转为大写，保留其他字节。构造长度未知的结果时使用 `Buffer`。

## 排序与归约

```text
job sample(x: u32, n: u32) -> u32 {
    rank keys, ids by i in n {
        x = (x + 7u) * 15u - x - 2u;
        yield x >> 21u;
    }
    fold value from 11u by j in n times 37u {
        yield keys[ids[j]] + j;
    }
    return value;
}
```

`rank` 依次产生 n 个键。结果包含原序键和稳定升序排列的完整下标。`rank keys, ids reverse by ...` 只反转同键次序。当编译器可以证明生产体等价于无额外副作用的单变量递推 `x = a*x + b`，并且键为更新后的 x 或其固定右移结果，就可以求出跨四次更新的系数。这样既保留每个键，也保留最后的 x。其他表达式按顺序求值。只有已证明的范围才可以直接用作计数表大小。详见[表达式分析](compiler/affine.h)和[排序运行库](runtime/proven_rank.h)。

`fold` 先分别对初值、次数和乘子求值一次，再按下标顺序执行生产体。初值可省略，默认为 0。每一步按 `acc = acc * factor + term` 计算，按 32 位回绕。生产体不能访问部分累加结果，因此编译器可以分成四个累加器，最后合并。生产体里的其他可见副作用仍按原序发生。两个语句都要求最后有一个 `yield`，不允许从生产体跳出、返回或嵌套另一条生产语句。[归约实现](runtime/rc_fold.h)及[端到端对照](tests/recurrences.py)包含禁用优化时也必须满足的语义。

## 在编译时发现实现

仓库每箱装 12 件。程序只指定箱数满足什么条件，以及在有多个答案时要哪一个。

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

运行 [装箱示例](examples/cartons.boy) 时，先试着只修改每箱容量。比如改为 16 件，不必修改求解代码。若改为 10 件，23 个候选中最大的箱数是 22，编译器会报告 221 件无解。把候选上界增到 27 后，声明域内全部有解。示例最后还调用了域外的 263 件，此时需要 27 箱，要让整份示例运行完，可以把上界设为 28。

```sh
make -s -j1 kit
build/goodboy run --explain examples/cartons.boy
build/goodboy run --explain examples/settlement.boy -- 10 2
build/goodboy check --explain examples/labels.boy
sh tests/native43/discovery.sh
```

原版装箱程序先猜有几件就用几箱。两件只需一箱，这个反例让它重建为 `(units + 11u) / 12u`。提案器见到 5 个输入，验证器实际检查了全部 257 个。示例中 263 件超出验证范围，仍按原条件找到 22 箱。

### 给运行中的小镇换一份规则

[码头小镇](examples/town.boy)提供普通的跨文件函数接口 `charge(b, d, p, r)`。四个参数依次为本金、账龄、困难户标志、志愿户标志。结账前可以在活动进程外选择[旧法](examples/town_old.boy)、[宽限期](examples/town_grace.boy)、[递增收费](examples/town_scale.boy)或本地可信的 `.boy` 实现。运行 `sh tools/town.sh`，第一行输入 `grace`，第二行输入 `+`，也可以一次性提供两项选择。

```sh
printf 'grace\n+\n' | sh tools/town.sh
```

工具在结账边界重新编译并从原始事件恢复历史，核对改法前可见的账本。每个点代表一天，a、b、c 表示三户各自首次赊购，问号查看账本，叹号结算一次，加号和减号分别表示捐赠一条面包和拒绝。账本依次显示日期、库存、店内现金和三户欠款。只保留总欠款的旧存档无法还原借款日期。工具接受原始事件串，不能替用户验证遗漏的交易。

### 声明的含义

- `discover fn` 接受 1 至 4 个 `u32` 参数并返回 `u32`。按参数顺序给出 `over` 的上界，各为带 `u` 的十进制正字面量。每个轴从 0 起，不含上界，各上界之积不超过 4096。任一参数越界时执行原始函数体。这里的四个参数限制的是编译期枚举的函数签名，单个参数的全部 32 位都可以影响结果。
- 普通函数体可用不可变 `let`、带花括号的 `if` 和 `else`、`return`、`u32` 与布尔表达式，遵守原有的回绕、比较、短路和错误顺序。禁止调用、修改变量、访问数组和外部效果。遇到可能触发的域内运行时错误，整个函数保留原始实现。等价只保证忠实执行所写规则。
- 另一种函数体只有 `first 变量 in 上界 { 布尔表达式 }`。变量为局部 `u32`，不可与形参同名。候选按 0 至上界减一的顺序求值，第一次成立即返回该候选，之后的谓词不求值。上界为 1 至 4096 的字面量，乘上域内点数不能超过 1,048,576。域内每个输入都必须找到答案，求解前触发错误或不存在答案均在编译时报出输入和候选。域外仍依次尝试候选，无解时报运行时错误。
- `check`、`emit`、`build`、`release` 和 `run` 共用前端。标量提案器只能看到提供给它的样本。编译器独立计算源码结果并逐点核验，任何一次不等都会否决对应公式。生成的程序只含入选实现和必要的原始路径。

也可以提供一份已能运行的纯函数，允许编译器尝试其他写法。

```text
discover fn fee(zone: u32, days: u32) -> u32 over (7u, 22u) {
    let base = days * 3u;
    if zone < 3u { return base; }
    return base + 9u;
}
```

[标签排版](examples/labels.boy)展示另一种选择。没有得到足够小的公式时，编译器可以验证二分查找实际会访问的每个候选。遇到试探可能触发异常或错误切分时放弃该方案。[结算日](examples/settlement.boy)有多个不连续的有效日期。编译器会尝试从预测错误中推导一个步长，只有能逐点保证仍会访问首个解才跳过其他日期。选择依据是整域工作量估计。实际输入集中在靠前答案时，顺序搜索可能更快。

### 限制和对照

在源文件名之前指定参数。使用 `build` 或 `release` 时先写输出文件名。解释写到标准错误。

| 参数 | 行为 |
|---|---|
| `--explain` | 输出猜想、反例、修订、验证范围和最终选择。较长表达式会截短 |
| `--discovery=source` | 按原始规则运行，保留 `first` 的编译期检查。下文的元组费用改用批量计算 |
| `--discovery=once` | 只允许首个公式或首个元组状态猜想，不允许修订 |
| `--discovery=passive` | 逐轮只补入首个错误点，不加入邻近和轴端点观测。使用第一版的公式和计数器路线 |
| `--discovery=basic` | 允许主动观测和修订，关闭后加入的搜索计划与加权状态 |
| 默认 | 允许公式、经核验的新搜索顺序以及下文的两种元组表示 |

每个受检的纯函数最多 4096 条内部指令。单次编译给原始解释保留 1.28 亿条指令的估算预算，另为部分核验步骤保留 6400 万次操作。普通优化可回退，无法完成 `first` 必需检查时拒绝编译。每次拟合最多 96 个不同观测、12 轮提案，每个候选最多 160 个节点。安装时按最终返回值依赖的节点数限额，普通函数不超过源码内部指令条数减一，`first` 最多 48 个。以上限制不保证计算时间上界。

## 给出规则和目标，由工具链选择行动

一份规则由普通的 `struct State` 与五个函数组成。用 `problem` 列出情境数量、动作数量和时限，`initial` 给出每个可能的起点，`goal` 判断是否完成，`label` 给动作命名，`step` 描述执行一次动作的结果。作者无需写 main 或指定选哪个动作。工具链提供 `blocked`、`act` 和 `observe`，只有后者的回答能用来区分情境。

以[渡口](examples/action_ferry.boy)为例。程序要在时限内保证送到，且尽量少询问。首次运行有十分钟，直接去代收点。时限缩至九分钟，必须看潮位。缩至八分钟，无法保证送达。

```sh
d=$(mktemp -d)
build/goodboy controller "$d/ferry" examples/action_ferry.boy
"$d/ferry" 10
printf 'falling\n' | "$d/ferry" 9
"$d/ferry" 8 || test "$?" -eq 3
build/goodboy plan "$d/nine.boy" examples/action_ferry.boy -- 9
printf 'rising\n' | build/goodboy run "$d/nine.boy"
```

`controller` 生成独立可执行文件，在启动时按当次公开参数求解。`plan` 生成普通的 .boy 源码，在生成时完成求解，产物不含世界模型与搜索器。两者都只能依据已声明的可见信息行动。调用方执行 `do`，回答 `ask`，直到收到 `done`。无保证解时退出 3，超出搜索容量时退出 4。两种情况都不会开始行动。详见[作者接口与保证范围](design/ACTION.md)。

可选的 `practice` 为一份规则编译出练习程序。每个输入产生一行不同搜索方法的实测费用。`remember` 从多行练习中学得一棵小决策树。使用 `plan --memory FILE` 或 `controller --memory FILE` 时，树只选择先尝试的搜索方法。每道题仍须依据新规则证明行动方案。详见[经验的积累和边界](design/PRACTICE.md)。

## 聚合表达式与 `watch`

[包裹计费](examples/parcels.boy)按到达顺序收费。较早的包裹重 `a`，新包裹重 `b`，这对包裹增加 `a * (b + 1u)` 的费用。先写一个能按完整数组计算的函数。

```text
fn fees(items: [u32]) -> u32 {
    return sum b in items {
        sum a in before b { a * (b + 1u) }
    };
}

fn main() {
    watch bill = fees with undo;
    append bill, 1u;
    append bill, 3u;
    append bill, 2u;
    print(show(bill));    // 16
    undo bill;
    print(show(bill));    // 4
    append bill, 1u;
    print(show(bill));    // 12
}
```

`fees(items)` 仍可直接调用。`watch bill = fees` 建立一份独立的空历史，读取 `bill` 得到对当前历史调用 `fees` 的 `u32` 结果。`append bill, expr;` 先求出 `expr` 的值，再追加一个事件，所以 `append bill, bill;` 会追加更新前的读数。声明时加上 `with undo` 才能使用 `undo bill;`，每次撤销最后一次尚未撤销的追加，空历史上没有效果。

`bill` 是块内的只读绑定。`let saved = bill;` 保存一个普通数值，后续追加不会修改它，也不能用 `undo saved;` 操作原历史。`rank`、`fold` 和 `bytes` 的生产体内不能声明或更新 `watch`。

### 更正历史中间的一项

把上述声明改成 `watch bill = fees with edits;`，可以同时追加、更正和撤尾。下标从 0 开始。以下代码放进 main，复用上面的 fees。

```text
watch bill = fees with edits;
append bill, 7u;
append bill, 5u;
print(show(bill));         // 42
replace bill, 0u, 11u;
print(show(bill));         // 66
undo bill;
print(show(bill));         // 0
```

`replace` 先求下标，再求新值，各一次，随后检查范围并替换。两者类型均为 u32。越界报错。`undo` 移除当前末项，空表时无操作，之前的更正仍然保留。每次更改后读数等于从头调用原函数。编译器可以根据表达式维护几个总数，或把历史分成区间，只更新受影响的部分。它保留各项原值以支持以后修改。已确认纯净但得不到紧凑方案的聚合式可重算，超出可识别纯函数范围的定义会被拒绝。详见[可编辑计算](design/EDITS.md)。

### 范围与空值

外层 `in items` 按下标从小到大遍历数组，绑定的是元素值。内层 `in before b` 遍历当前位置之前的所有元素，排除当前位置。两个重量相同的包裹也有先后顺序。再嵌套一层必须引用紧邻的外层绑定，不能跳过它，内外层也不能重名。

| 形式 | 合并方法 | 空范围的值 |
|---|---|---:|
| `sum x in items { expr }` | 加法 | `0u` |
| `product x in items { expr }` | 乘法 | `1u` |
| `maximum x in items { expr }` | 无符号最大值 | `0u` |
| `parity x in items { expr }` | 逐位异或 | `0u` |

目前这种定义须为一个接收 `[u32]` 并返回 `u32` 的函数，函数体只有一条返回聚合表达式的语句。可使用 `u32` 十进制字面量、事件值、括号和二元 `+ - * & | ^`，按普通表达式的优先级和 32 位回绕规则计算。聚合范围最多嵌套 12 层。

`watch` 也能识别[普通循环写法](tests/native43/loops.boy)。函数先初始化一个累加器，用一至四层 `each` 遍历位置，最外层界为 `len(items)`，内层界为紧邻外层的下标。最内层只执行 `t = t + expr;`、`t = t * expr;` 或 `t = t ^ expr;`，初值分别为 `0u`、`1u`、`0u`，最后返回 `t`。表达式只能读取已绑定位置的元素和常量。右侧必须按实际优先级匹配，例如求异或后再累加应写成 `t = t + (items[i] ^ items[j]);`。形状不匹配的普通函数仍可照常调用。

### 从有序事件组合学习状态

[订单费用](examples/event_charges.boy)用三层循环枚举所有位置递增的三笔事件。作者只写费用函数和完整历史的批量计算。运行时可以追加、读取和撤销。

```text
fn charge(open: u32, confirm: u32, refund: u32) -> u32 {
    if refund != 3u || confirm != 2u { return 0u; }
    if open == 0u { return 7u; }
    if open == 1u { return 11u; }
    return 0u;
}
fn bill(xs: [u32]) -> u32 {
    var fee = 0u;
    each i in len(xs) {
        each j in i {
            each k in j {
                fee = fee + charge(xs[k] % 4u, xs[j] % 4u, xs[i] % 4u);
            }
        }
    }
    return fee;
}
```

```sh
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
```

输出依次为 0、0、0、7、0、0、7。编译器最初不保存前缀。三元组 `[0,2,3]` 显示这会漏收 7。先用后缀 `[2,3]` 区分不同开单，再用 `[3]` 区分已确认的开单，得到四类前缀。最后发现两个加权和就足够，分别保存尚可参与后续组合的开单费用总和、已确认组合的费用总和。总额另计。新增退款可以参与每个已有组合。无须手写这些状态和更新顺序。

此写法要求 2 至 4 层严格前缀循环、零初值和加法累加。费用函数使用上文普通纯函数体，参数按时间从早到晚排列，每个实参均为同一数组元素对共同字面量取余，模数 1 至 16。模数的层数次幂不超过 4096 时才尝试学习。对每个深度，后续事件能揭示不同费用的前缀必须区分。编译器也能改用若干个加权量联合表示一个前缀，最多 63 个辅助量、2048 条加权转移。所有计算按 `u32` 回绕。

每种方案都要在全体元组上核对输出。追加时从深到浅累加，以免把同一事件重复用在两个位置。撤销时从浅到深相减，先恢复各自依赖的旧值。每次新增的子序列都恰好以新事件结尾，因此这些更新对任意可容纳的历史长度成立。成功时仅带撤销的版本另存每次追加的事件。若元组规模、状态或转移量超限，费用可能报错，或选择了 `--history=batch`、`--history=source` 等对照模式，本路径会保留事件并重算批量定义。该回退规则只适用于已识别的纯元组费用循环。

### 编译模式、代价和复验

默认模式会尝试推导更新公式，并检查空历史和追加一步时的等式。计费例中，编译器可以先记住总重量，下一笔收费等于原总重量乘以 `b + 1u`，再将 `b` 加入总重量。撤销时先恢复原总重量，再扣掉这笔费用。和与异或可以逆向更新，乘积与最大值通过日志恢复旧值。

更新代价取决于表达式。[这个三层例子](tests/native43/hiddenB.boy)需要知道新读数与每个旧读数的差的平方中哪个最大。编译器保留输入日志，在新读数到达后扫描严格前缀。这样的 `maximum`、`product` 或 `parity` 内层可以使用自身事件和紧邻外层事件，内部不能再有聚合。多个这样的项可[共用一次扫描](tests/native43/deferred.boy)。已有 n 个事件时，一次扫描为 O(n)，连续追加 n 次总计 O(n²)。即使没有启用撤销，这条路径也需要保留事件。日志按历史长度增长，撤销后已分配的容量可复用。

参数放在第一个源文件之前。`build` 和 `release` 需要先写输出路径。各 `--history` 模式任选其一，不写时使用默认推导。

| 参数 | 用途 |
|---|---|
| `--explain` | 向标准错误打印状态、更新关系、每个事件的日志字数和需要扫描的项。较小的表达式还会尝试找出当前读数相同、后续读数不同的短历史。短例只用于说明 |
| `--history=source` | 只维护源码中已经写出的聚合。若某个内层聚合需要尚未到达的外层事件，编译会失败。可对照[显式提取总重量的版本](tests/native43/explicit.boy) |
| `--history=batch` | 保存事件，每次编辑后用原批量函数重新计算。仍要求函数属于可识别的纯函数范围，可用于核对输出 |
| `--history=tree` | 仅用于 `with edits` 的消融。关闭按位置算差值和直接拆分前缀积的优化，尝试按有序位置组合构树。如果超出表示预算，允许重算 |

对于只追加或只支持撤尾的原有聚合表达式，默认模式无法证明更新规则或推导超过预算时会报告错误。[跨层依赖的例子](tests/native43/unproved.boy)可用批量模式运行。这两种声明不会自动切换为批量重算。`with edits` 使用单独的推导流程，对它指定 `--history=source` 也会执行批量重算。

```sh
make kit
build/goodboy check --explain examples/parcels.boy
printf '132?-?1\n' | build/goodboy run examples/parcels.boy
build/goodboy build build/explicit --history=source tests/native43/explicit.boy
build/goodboy release build/replay --history=batch examples/parcels.boy
printf '132?-?1\n' | build/explicit
printf '132?-?1\n' | build/replay
```

这里的 `?`、`-` 是示例程序约定的查询和撤销字符。每行结束还会打印一次读数，三个程序都依次打印 `16`、`4`、`12`。

在解压目录中，`sh tests/native43/language.sh` 可用构建好的工具链运行[语言回归测试](tests/native43/language.sh)。若原始源码包保存在解压目录旁边，可运行下面的[独立测试](tests/native43/offline.sh)。它会重新解压，在不含 `python` 或 `python3` 的 `PATH` 下用系统 C11 编译器、Make 和 Shell 工具构建，再编译并运行 `.boy` 示例和语言测试，最后清理临时目录。

```sh
sh tests/native43/offline.sh ../goodboy-0.4.3-dev.tar.gz
```

## 内存与现有限制

普通程序的分配来自进程内存池。编译器能证明临时数据不会活到下一次迭代时，会在循环内重用空间，包括经辅助函数分配的临时行。一次调用可能经数组或记录参数保存引用，或写入外部字符串、数组、记录时，编译器保守地保留存储。函数提前返回时仍能交付有效数据。没有跟踪式垃圾回收，长时间累积数据或无法证明安全的循环仍可能增长。任务模式在每次请求之后重置内存池。临时文件在对应区域回收时自动关闭，长期持有的文件应显式调用 `file_close`。

编译器按实际调用关系传播分配信息。互相递归的函数如果没有通往任何分配操作的路径，就不需要为它们保存和恢复内存池位置。循环内新建的固定绑定缓冲区可以在本轮结束时回收，引用若被写入外层变量或传给可能保存它的函数，编译器会保留相应存储。

静态检查在运行之前完成，`goodboy check` 无需 C 编译器。生成机器码仍使用 C 后端。目前暂无用户定义的泛型、模块导入或包管理器。编译器要求每个源文件不超过 1 MiB，最多 1024 个顶层定义、每个函数最多 64 个参数，表达式和块的嵌套均有限制。它还没有为编译不受信任的代码提供隔离。

## 任务程序

一个 `job` 接收一至三个 `u32` 参数并返回 `u32`。同一个程序可以定义多个任务。比如从三次读数中取中位数，完整程序见 [median.boy](examples/median.boy)。

```text
job median(a: u32, b: u32, c: u32) -> u32 {
    let readings = new u32[3u];
    readings[0u] = a;
    readings[1u] = b;
    readings[2u] = c;
    rank value, order by i in len(readings) { yield readings[i]; }
    return value[order[1u]];
}
```

```sh
make kit
build/goodboy build build/sensor examples/median.boy
printf 'median 19 200 21\n' | build/sensor
build/sensor --test examples/median.test
```

查询输出 `00000015`，即十进制 21。测试命令全部通过时静默退出。

## 工具和协议

| 命令 | 用途 |
|---|---|
| `goodboy check FILE.boy …` | 检查全部源文件的名字、类型和作用域，不调用 C 后端 |
| `goodboy run FILE.boy … [-- ARGS …]` | 在临时目录开发构建，读取标准输入并运行，退出时清理 |
| `goodboy emit FILE.boy …` | 打印生成的 C，便于检查边界检测和类型诊断 |
| `goodboy build OUTPUT FILE.boy …` | 开发构建，成功后原子替换 OUTPUT |
| `goodboy release OUTPUT FILE.boy …` | 优化构建，浮点乘法和加法分别舍入 |
| `OUTPUT --test FILE …` | 逐行执行输入与预期值，首个错误返回非零退出码 |

Linux ARM64 原生开发工具链每次构建都会读取和检查所有源文件。整数常量单独存放。工具链可把链接后的布局保存在 `OUTPUT.gbo`，其中省去整数池的内容。生成代码、常量池长度、安装路径及工具链标识全部匹配时，编译器把本次常量填入该布局，写出完整程序。没有整数常量的程序也可以复用布局。工具链安装后请保持目录内容不变，在可信目录构建。请为编译器保留 `OUTPUT.gbo`，并行构建各用独立的输出路径。如曾原地替换工具链或怀疑缓存损坏，删除该文件即可重新链接。发布构建独立生成优化代码，直接使用源程序的常量。

在任务模式下，普通输入是入口名、空格和十进制参数，以换行结尾。每个答案是八位小写十六进制，并立即刷新输出。测试行在参数之后多一个期望值，可写成无前导零的十进制或带 `0x` 前缀的十六进制。前导零表示八进制。测试文件不能为空。每行含换行应不超过 511 字节。

标准库随工具链一起编译，入口在 [goodboy.h](stdlib/goodboy.h)。常用功能包括字节缓冲区、稳定索引排序、计数表、小窗口优先队列、矩阵乘法、二值网格、十进制大整数、字节正则、流式 JSON、SHA-256、日期和文本处理。接口和限制见 [标准库头文件](stdlib/api.h) 和 [排序接口](runtime/order.h)。具体的伪随机序列、单词生成和校验和公式由项目定义。

## 由程序行为推导有界函数

实验命令 `derive` 接收一个确定性的二元整数观测程序。给它一个入口编号作为命令行参数，标准输入每两行给出一对整数 x、y，每对只输出一行十进制整数。只对自己信任的源文件使用此命令，它会编译并运行输入程序。下面从调度应用的第四个观测量推导一个独立程序。

```sh
make -s kit
D=$(mktemp -d)
build/goodboy derive "$D/legs.boy" 28 4 tests/native43/apps/first.boy
printf '%s\n' -5 3 6 -2 | build/goodboy run "$D/legs.boy"
```

输出依次为 8 和 10。第二个参数是半径 R，范围 3 至 32。裁判缓存偏移从 −R 到 R 的全部整数对的输出。第一条路径每次只给表达式搜索器 12 行，找到反例后替换一个样本，最多猜六次。如果仍无解，内置工具会用**完整网格**求解形如 `floor((a*x+b*y+c)/d)` 的整数函数。对每个读数 z，它要求 `d*z ≤ a*x+b*y+c ≤ d*z+d−1`。此路径只尝试 1 至 32 的正分母，所有读数的绝对值须不超过 2⁴⁰。

两条路径都须在整个方形上成立。编译器还会编译新程序，直接比较两份可执行程序在方形上的逐行输出。只有两重校验都通过，才写入一个全新的目标文件。输出的 `predict` 在方形外报错。输入程序需要对每个整数对有独立、稳定的答案。一次运行不能核验外部状态、随机性、事件顺序或副作用。

默认先使用简短的启发式排序。找不到候选时，工具链还会用 `goodboy-search` 配对子表达式。后者限于坐标绝对值不超过 28、样本值绝对值不超过 1,500,000,000 的题目。可设置 `GOODBOY_SEARCH` 为受信任的自定义求解器可执行文件路径，替换整个内置搜索并关闭完整网格求解。它读 12 行 x、y、观测值，输出一行前缀表达式和尝试数。用问号表示没有答案。验证过程相同。

## 研究命令与证据范围

`goodboy induce grow DB OUTPUT.boy` 接收 12 行三元组，输出候选、尝试数、不同列数、CPU 微秒和活跃概念数。DB 是已有的本地文件，允许为空。只有发现候选时才生成程序。其表达式使用前缀记法，叶子为 `x y 0 1`，二元运算 `+ - * m n` 依次为加、减、乘、最大、最小，`a` 是一元绝对值。长度上限 95。归纳和复核要求中间数可用有符号 64 位整数表示。生成的常规 Goodboy 程序遵循语言的回绕规则。样本一致不能推出其他输入正确。

`goodboy absorb grow DB TERM` 接收 128 行带答案的三元组。它先重新验证候选，再向标准输出写出更新后的库。请写到另一个文件，成功后替换旧库。结合独立验证用例使用。两次出现的带参数子结构可以进入未来搜索。用 `goodboy vocabulary grow DB > learned.boy` 导出普通的函数声明。库由用户显式保存，普通构建不向全局目录写经验。

`goodboy discover OUTPUT.boy PLAN` 用交互协议探索未知快照的隐藏状态。它发出 `S` 请求一个起点，或发出 `A TOKEN INTEGER` 请求从快照分叉。对端回复一个 32 字符的句柄及最简分数的分子、正分母。所有字段由空格分开。成功时保存独立预测程序和探测计划。用 `goodboy calibrate PLAN N` 在同一协议上初始化 N 个新快照。初始化行以 `I` 开头，随后是句柄和两组或三组有理数。将这些分数依次作为预测程序的命令行整数参数，之后每行输入一个新动作。它逐行输出更新后的分数，第一组是预测读数。没有匹配模型、分母为零或数值超出实现上限时可能失败。

`goodboy dream` 读取已通过验证的前缀式和各自的 12 行示例，生成可选的候选排序程序。其输出可保存为文件，使用环境变量 `GOODBOY_POLICY` 在归纳时选用。第一轮未见任务的正确率下降，因此没有默认启用。所有这些命令在本机使用普通程序执行，运行不要求外部模型、Python 或网络。

### 让下一次搜索使用过去的经验

下面四个命令是 0.4.3-dev 的有限域实验。它们使用上一节的前缀表达式，面向两输入整数问题。学习和搜索在本机运行，不需要 Python 或模型服务。每行输入为三个以空格分开的十进制整数 `x y z`。输入坐标须在 −28 至 28 之间，读数限于正负十亿。所有文件均为可信本地实验数据。状态随当前搜索器使用，升级实验版本后应从课程重建。

```sh
build/goodboy study rank - prior.db < lessons.txt
build/goodboy study merge - saved.db < lessons.txt 2> comparisons.csv
build/goodboy questions saved.db
build/goodboy reflect prior.db shorter.db active > proofs.csv
build/goodboy infer shorter.db answer.boy < sample.txt
```

- `study rank DB NEW [ROWS]` 从 `DB` 接着学，用 `-` 从零开始。每道练习默认占 128 行，可指定 128 到 3261 行。前 12 行用于猜测，其余行只用于核对。核对通过后，记录成功程序中短子表达式的 42 类计数，每类最多记 6 次。要核对整个方形，可在前 12 行之后给出所有 3249 个坐标及真值，设 `ROWS` 为 3261。行数本身不保证坐标覆盖。
- `study merge DB NEW [ROWS]` 在练习中寻找重复的搜索动作，每题最多核验 12 对。只有在整个方形同值的动作才可省略，遇到不同的搜索前缀就恢复普通搜索。`questions DB` 从记下的反例中挑出最多两个有区分力的坐标供试验。更换观测也可能让下一题更难解。
- `reflect DB NEW active|random` 从计数快照或零开始，无需题目。它针对自身搜索中的疑似重复动作提出问题，最多完整核验 640 对。`active` 使用已找到的反例筛选后续问题。`random` 随机排列初始假设。标准输出为核验记录，统计写入标准错误。
- `infer DB [OUTPUT.boy]` 每题只读 12 行。指定输出文件时仅接收一题，找到符合样本的候选才写文件。省略文件可批量搜索。设置 `GOODBOY_BUDGET` 可将每题上限设在 4 至 16000 次之间。输出的四列依次是候选或 `?`、尝试数、搜索 CPU 微秒和是否通过给定数据。最后一列在归纳时只说明 12 行相符。生成的程序每两行读入一对整数并打印预测。用于业务前需要独立核对预期输入域。
- 学习和归纳的目标文件必须是新路径。普通 `build` 和 `release` 不读取这些经验，也不会自行学习。

## 交互示例 · 仪器辨识

`examples/instrument.boy` 是普通 Goodboy 源程序。它假定仪器有八个二值开关，读数为 0 到 3 的一个数字，确定且最多依赖四个开关。运行时只给它测量结果，无需 Python 或模型。先发一行 `?`，每读到一个 0 到 255 的十进制设置，就回一行对应的数字。二进制的最低位表示第一个开关。最多 24 次测量，遇到以等号开头的行便完成本轮。下一轮再次发送 `?`，或关闭标准输入。

- `= 165 2233001100112233` 表示只有一个函数与所有测量相容。将输入同 165 按位与，找到结果在 165 的 16 个子掩码按整数升序排列时的位置，取字符串对应数字。例如输入 164 得到 3。掩码是足以表示结果的一组开关，可能包含无关项。
- `= ?` 表示测量用尽，仍有多种不同的函数符合已知读数。
- `= !` 表示没有符合前提的函数。任何有限次的一致都不能证实仪器本身遵守前提。若第五个开关有隐蔽影响，程序也可能给出错误的条件结论。

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

## 交互示例 · 允许任意开关起作用

[examples/inquire.boy](examples/inquire.boy) 也是普通的 Goodboy 源程序。适用于八个二值开关、四种无噪声读数、重复测量结果不变的设备。任意开关组合都可以影响结果。程序没有设备公式，每台设备都从头开始。

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire
```

先发一行 `?`。收到一个 0 至 255 的十进制数时，按其各位设置开关，最低位是第一个开关，回复一行 `0`、`1`、`2` 或 `3`。在第 24、48、96 次读数后，程序各发一行 `= 标志 预测表 说明`。这些报告无需回复。单独一行 `.` 才表示本轮结束。此时可以关闭输入或再发 `?`。

- 预测表按设置 0 至 255 的顺序给出 256 个数字。`1` 标志表示暂时采用，`0` 表示仍有保留。两者都可能出错。
- `project=m` 用开关掩码 m 查表。`xor=d/e` 猜测设置异或 d 时读数异或 e。`edit=p~q` 猜测把 p 与 q 不同的那些位从 p 的取值换成 q 的取值会保持读数，其余位不限。多条以逗号分隔，局部替换只显示前五条。`rules` 统计接受的局部替换，`free` 是这些变换把设置分成的组数。
- `min` 是能解释目前全部读数的最少开关数。`gap` 是从未出现的局部设置最少需要指定多少位。例如 `gap=6 hide=63/3` 表示还没测过任何满足 `(x & 63) == 3` 的设置。只改变这组设置的读数，仍能符合全部观测。
- `holes` 是在用邻近样本补全之前的未知位置数。`age` 记录每四步复查时整表持续不变的步数。`drop` 和 `last` 记录内部规则的失误次数与最近一次失误。它们可能涉及两次报告之间的临时猜测。
- `break=49/64/1/2` 表示上一次公开的整表预测首次被第 49 次读数推翻，在设置 64 上原先预测 1，实测 2。`break=-` 表示尚无这样的反例。
- 运行 `build/inquire verify` 时，第 96 次报告之后继续回答余下的 160 个问题。最后的 `= verified 实测表 min=… break=…` 中，最少开关数就是设备实际依赖的开关数。只要还有一个没测过的位置，就不能无条件地认证整表。
