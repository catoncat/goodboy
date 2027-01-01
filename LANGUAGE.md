# Goodboy 0.3 语言说明

Goodboy 可以编译普通命令行程序，也能生成持续处理请求的可执行文件。编译器自行解析带类型的源文件，解析名字、检查类型和求值顺序，再把检查过的操作翻译成 C11。0.2 的任务程序仍可使用兼容语法。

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

- `int` 是有符号 64 位整数，`u32` 是无符号 32 位整数。十进制字面量默认为 `int`，后缀 `u` 表示 `u32`。转换必须显式写为 `int(x)` 或 `u32(x)`。转换到无符号整数保留低 32 位。加减乘按位宽回绕，整数除法向零截断，最小负数除以负一回绕。除零会终止程序。左右移只接受两个 `u32`，移位量必须小于 32。
- `bool` 的值为 `true` 或 `false`。条件必须为布尔值。逻辑运算 `&&`、`||` 短路。算术、比较、位运算和逻辑运算的优先级与 C 一致。参数及操作数按从左到右求值，赋值先确定目标位置，再求右值。
- `str` 是不可变字节串，支持 `+`、`==` 和 `!=`。下标返回 `u32` 字节值。双引号中可写 UTF-8、反斜杠、引号、换行、回车、制表和空字节转义。长度与切片均按字节计算。
- `struct` 定义记录，按声明顺序传入每个字段构造值，赋值时按值复制。直接递归的无限大小记录会被拒绝，可以通过数组间接递归。
- `new T[n]` 分配固定长度、元素清零的数组，类型为 `[T]`，长度和下标均为 `u32`。数组复制时共享元素。经参数、记录和别名的访问同样检查边界，越界终止。可以用 `new [int][n]` 分配数组的数组。
- `let x = ...;` 固定一个绑定，`var x: int = ...;` 可以重新赋值。两者都要求初始化，类型标注可省略。固定数组绑定仍允许写入元素。函数参数是可重新赋值的局部副本。块引入作用域，内层可遮蔽外层。名字使用 ASCII 字母、数字、下划线，不以数字开头，最多 95 字节。
- `if`、`else if`、`else` 和 `while` 使用花括号。`each i in n` 只求一次上限，`i` 是从零开始、小于上限的只读 `u32`。支持 `break`、`continue`、递归和 `return`。有返回值的函数需要能静态确认所有路径都返回，循环后可能需要显式返回语句。单行注释用 `//`，块注释用 `/* … */`。

## 输入输出和数据处理

| 函数 | 约定 |
|---|---|
| `argc()`、`arg(i)` | 参数个数与第 i 个参数，不含程序名 |
| `read_line()`、`eof()` | 去掉 LF 或 CRLF，保留内嵌零字节。最后一行可以没有换行。一次读取未取得任何一行时 `eof()` 才为真 |
| `print(s)`、`write(s)` | 写一个字符串，前者追加换行并刷新 |
| `len(x)`、`slice(s, a, b)` | 返回字符串字节数或数组长度，切片使用左闭右开区间 |
| `parse(s)`、`show(n)` | 严格十进制有符号 64 位解析及整数格式化。非法字符、空白和溢出会报错 |

## 编译器能利用的两个约定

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

普通程序的分配来自进程内存池。编译器能证明临时数据不会活到下一次迭代时，会在循环内重用空间，包括经辅助函数分配的临时行。一次调用可能经数组或记录参数保存引用，或写入外部字符串、数组、记录时，编译器保守地保留存储。函数提前返回时仍能交付有效数据。没有跟踪式垃圾回收，长时间累积数据或无法证明安全的循环仍可能增长。任务模式在每次请求之后重置内存池。

静态检查在运行之前完成，`goodboy check` 检查纯带类型文件时不调用 C 编译器。生成机器码仍使用 C 后端。0.3 暂无浮点基本类型、泛型、模块导入或包管理器。编译器要求每个源文件不超过 1 MiB，最多 1024 个顶层定义、每个函数最多 64 个参数，表达式和块的嵌套均有限制。它还没有为编译不受信任的代码提供隔离。

## 0.2 兼容任务

兼容语法用来写按行接收请求的原生程序。每个公开入口接收一至三个无符号 32 位整数，返回一个无符号 32 位整数。编译器生成入口表、分派代码和测试入口。可以在一个可执行文件里放多个任务，连续处理多个请求。

```c
job triangles(start, n) {
    vec U sums(n + 1ull);
    sums[0] = start;
    each i in n { sums[i + 1] = sums[i] + i + 1; }
    return sums[n];
}
```

保存为 `triangles.boy` 后，在仓库根目录运行下面的命令。两行输出应为 `0000000a` 和 `00000007`。

```sh
make kit
build/goodboy build build/demo triangles.boy
printf 'triangles 0 4\ntriangles 7 0\n' | build/demo
```

### 兼容语法与类型

- `job name(x, y) { … }` 声明一个入口。入口名、普通函数名和全局声明应在整个模块中唯一。编译器按命令行文件顺序拼成一个翻译单元，辅助函数应放在首次使用前。
- `each i in expression { … }` 对上限求值一次，转为 U。i 从 0 自增到上限之前。循环内可以使用 break 和 continue，花括号必需。
- `vec T v(count);` 分配请求期的零初始化向量。T 为单个类型名。count 求值一次，按 size_t 计。直接访问 `v[index]` 会检查上下界，越界会输出错误并终止。下标只求值一次。请勿用其他类型的局部变量遮蔽同名向量。
- `rank key, order by i in (n) using ((U)(seed + 7*i) & 15);` 对 n 求值一次，再依次生成 n 个 U 键。key 存原序键，order 存稳定升序排列的下标。两者均有直接下标检查。写作 `rank key, order reverse by ...` 可以让相同键按下标降序排列。值域提示只影响算法选择，超界时回退到通用排序。
- U、I、Z、B 和 F 分别表示 uint32_t、int32_t、uint64_t、uint8_t 和 double。算术转换、运算符、结构体、普通函数、指针和控制流采用宿主 C11 语义。U 的溢出按 2³² 取模。带符号整数溢出与非法移位仍属未定义行为。
- 源文件可以写 C 风格注释，不支持预处理指令、C 的双字符与三字符替代记号或反斜杠续行。分组与调用存在歧义时请写成 `v[i]`。保留 `job`、`each`、`vec`、`rank` 和 `__ra_` 前缀。单个源文件不超过 1 MiB，嵌套上限 256 层。

### 兼容程序的存储与边界

`alloc(bytes)` 返回 16 字节对齐的清零空间。请求结束后缓冲区由运行库统一清零并复用。向量及缓冲区指针不能跨请求持有，也不能自行释放。进程可能保留历史上用过的大块内存。运行库面向单线程顺序请求。

前端按词法结构识别直接向量访问。显式转换、指针别名、传入原生函数后的指针、普通 C 数组和指针运算没有自动边界检查。后端负责静态类型诊断，两种后端能拒绝的 C 写法存在差异。只编译可信输入。

## 工具和协议

| 命令 | 用途 |
|---|---|
| `goodboy check FILE.boy …` | 检查所有源文件，兼容程序还会调用原生后端，检查不运行程序 |
| `goodboy run FILE.boy … [-- ARGS …]` | 在临时目录开发构建，读取标准输入并运行，退出时清理 |
| `goodboy emit FILE.boy …` | 打印生成的 C，便于检查边界检测和类型诊断 |
| `goodboy build OUTPUT FILE.boy …` | 开发构建，成功后原子替换 OUTPUT |
| `goodboy release OUTPUT FILE.boy …` | 优化构建，浮点乘法和加法分别舍入 |
| `OUTPUT --test FILE …` | 逐行执行输入与预期值，首个错误返回非零退出码 |

在任务模式下，普通输入是入口名、空格和十进制参数，以换行结尾。每个答案是八位小写十六进制，并立即刷新输出。测试行在参数之后多一个期望值，可写成十进制或带 0x 前缀的十六进制。测试文件不能为空。每行含换行应不超过 511 字节。

标准库随工具链一起编译，入口在 [goodboy.h](stdlib/goodboy.h)。常用功能包括字节缓冲区、稳定索引排序、计数表、小窗口优先队列、矩阵乘法、二值网格、十进制大整数、字节正则、流式 JSON、SHA-256、日期和文本处理。接口和限制见 [标准库头文件](stdlib/api.h) 和 [排序接口](runtime/order.h)。赛题使用的伪随机数、单词生成器和折叠函数由使用者在项目中实现，不是内置操作。
