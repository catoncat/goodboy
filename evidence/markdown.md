# Markdown 单项消融

2027-01-01，在 Apple M4 上的 Debian ARM64 虚拟机中，Racce 0.1.0 的 GCC 发布版单独编译 Markdown。两个版本都先生成完整的 Markdown 文档，再从文本解析出完整 HTML，最后计算校验值。保留版按语法上界分配两个缓冲区，直接写入字节，利用 `word_into` 返回的末指针接着写。

| 实现 | 第 1 轮 | 第 2 轮 | 第 3 轮 | 第 4 轮 | 中位数 | 峰值 RSS 中位数 | 题目 tokens | 变更 tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 原版，逐次调用 Buf | 0.8251 | 0.8008 | 0.8073 | 0.8061 | 0.8067 | 904 KiB | 687 | 179 |
| 保留版，直接写入 | 0.5565 | 0.5635 | 0.5530 | 0.5495 | **0.5548** | 904 KiB | 738 | 169 |

计时单位为毫秒。保留版单题耗时降低 31.2%，增加 51 个源码 tokens，表格变更减少 10 个 tokens。原版和保留版交替两轮 ABBA，每次由官方 `engine/clock.c` 循环发送 24 个 3,000 块的输入，至少 0.13 秒，取后半段耗时的中位数。未绑核。每次输出均逐条核对[官方答案](https://compilerbench.github.io/leaderboards/data/numbers.json)。两版在当时的工具链中都使用与 `aux.ra` 相同的 `word_into` 函数体，仅将函数改名以免与旧版库重名。源码及变更 tokens 只计 Markdown 两个文件，公共辅助函数未计入本表。

此前使用旧版库做了四轮 0.08 秒的初筛。原版 0.872 ms，只预留 Buf 容量 0.853 ms，普通文本改成批量复制 0.790 ms，直接写入 0.618 ms。这组测量与上表的辅助函数版本不同，适合组内比较。

## 容量和校验

- 每个短语最多十个六字母的单词。原文最多 109 字节，HTML 最多 199 字节。标题和换行使原文每块最多 114 字节。列表项、换行及整组起止标签给 HTML 最多再加 21 字节。
- 变更版最多三列。每行原文最多 3 × 109 + 11 = 338 字节。HTML 最多 3 × (199 + 9) + 10 + 17 = 651 字节，分配 656 字节。跨行的组标签计入所属组。两版均将块数先转成 64 位无符号数，再乘容量并加一个终止字节。32 位块数的最大乘积在 ARM64 的 `size_t` 和 `ptrdiff_t` 范围内。
- GCC 和 TinyCC 两版均通过原题 144 例、变更 126 例。保留版还通过 macOS Clang 的 ASan 和 UBSan。两组各含 96 个随机样例和 24 个边界样例。随机生成器用 Python `random.Random(1701)`，每次依次取 `getrandbits(32)` 和 `randrange(160)`。边界取 0、1、9、2026、2774813107、4294967295 六种种子与 0、1、2、40 四个块数的所有组合。原题另含 24 个官方完整输入，变更另含官方 3 例及种子 0、137、4294967295 的 3,000 块输入。额外答案由官方 `engine.oracle` 计算。

在装有当前 Racce 和官方计时器的 ARM64 环境中，可从仓库根目录复测保留版。

```sh
mkdir -p build/markdown
/kit/racce release build/markdown/app fighters/racce/jobs/aux.ra fighters/racce/jobs/markdown.ra
python3 -c 'for i in range(24): print("markdown", 2774813107 + i * 7919, 3000)' > build/markdown/questions
/fast/clock build/markdown/questions .13 40 10 build/markdown/errors -- build/markdown/app
```

原版 SHA-256 为 `dea710088b180ea93a18863c89a74d4a1a6dae7e8b1f80eeb86f333dfd0ab474`，保留版为 `7c1018f2bfb3385b473cd22a1c9a379ef53bfd037146ad3ebd8c1dc7d7ed8b93`。
