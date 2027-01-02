# 跨题评测复验

下文路径相对复跑时的临时目录。归档保存关键源码、快照、汇总表和编译索引 `verified.csv`。逐题输入、二进制和输出由脚本重新生成。

从仓库根目录执行 `sh tests/native43/growth.sh "$(mktemp -d)" build/goodboy`。训练和考试记录分别在 train.csv 与 exam.csv。每次独立调用只读 cases/ID.sample 的前 12 例。cases/ID.txt 保存全部 128 例，种子为 849221 加题号。用 `bin/judge "$prefix" < cases/ID.txt` 复判。pass 为 128 例全对，wrong 的末列依次记录首错行号、x、y、预测和真值，none 表示未求出候选。

训练按题号顺序只运行 grow。snapshot 表示开始本题前已训练的题数。只有裁判通过才用全部 128 例分别更新三份记忆。memory/0、10、50、100 保存只读快照。考试共 16×4×6 次，fixed 读空库，cache 与 whole 读 whole，open 读 open，grow 与 plain 读 grow。考试不回写。cpu_us 为引擎报告的搜索成本，db_bytes 为搜索前库大小，program_bytes 为生成源码字节数。

生成的源码按 source/阶段/快照-模式-题号.boy 保存。每个考试通过项在 verified/index.csv 都有编译记录。相同源码经 cmp 确认后复用可执行文件，每次重新输入 cases/ID.in 中交替的 x 和 y。用 `cmp cases/ID.expected verified/快照-模式-题号.actual` 复验全部 128 行。缺少输出、编译失败或程序输出不符会终止评测。只有全程完成后才写出本说明。
