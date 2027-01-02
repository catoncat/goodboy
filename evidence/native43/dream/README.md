# 追加练习与策略复验

下文路径相对复跑时的临时目录。归档保存策略、训练流、库、汇总表和编译索引 `verified.csv`。逐题输入、二进制和输出由脚本重新生成。

从仓库根目录运行 `sh tests/native43/dream.sh GROWTH_DIR "$(mktemp -d)" build/goodboy`。两条支路均从 growth 第 100 题后的 grow 库开始。replay 逐题复制 1–64 题，dream 每次用原始第 100 题库和种子 71291 加序号独立生成练习。每题只给归纳器前 12 行。独立裁判核对全部 128 行，通过才将本题加入所在支路的库。stream 仅含通过的自造题，每个前缀后跟该题前 12 行。用 `goodboy dream < stream | cmp - policy` 可核对策略文件。

train.csv 和 exam.csv 记录归纳结果。snapshot 为处理本题前累计练习题数，包含先前失败的练习。pass 表示 128 行全对，wrong 的末列为首错行号、x、y、预测与真值，none 表示未求出前缀。cpu_us 为引擎报告的搜索开销。考试 101–116 和 201–212 的种子均为 849221 加题号，各以五个配置独立调用 grow，考试不更新库。awake 用原库，extra 在原库上设 GOODBOY_BUDGET=48000，replay 用重放库，dream 用自造题库，method 在自造题库上设 GOODBOY_POLICY 指向 policy。其余配置不继承这两个环境变量。

cases 下的 replay、dream、exam 分别保留原始题表、样例、程序输入和期望值。用 `bin/judge "$prefix" < cases/exam/ID.txt` 复判考试。生成源码在 source/阶段/快照-模式-题号.boy。每个考试通过项还需实际执行，verified/index.csv 记录按源码逐字节核对后复用的编译结果。用 `cmp cases/exam/ID.expected verified/快照-模式-题号.actual` 核对输出。全部流程完成后才写出本说明。
