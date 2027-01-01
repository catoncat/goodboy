# Goodboy 0.4.2 语言说明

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

```sh
printf '2 + 3 * (9 - 4)\n1 / 0\n2 + 2\n' | build/goodboy run examples/calc.boy
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- 'green tea' 125 3 cake 405 2
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
build/goodboy run examples/numeral.boy -- 2 110101
```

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
