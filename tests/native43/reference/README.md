# DreamCoder 识别网络外部对照

这里单独测一项能力。给出 12 组整数输入输出，让网络估计生成表达式时各个操作出现的概率。调用方可以把这些概率交给同一个搜索器。Goodboy 的构建、执行和训练都不加载这里的依赖。实验没有运行 DreamCoder 的完整搜索、库学习或多轮唤醒与睡眠流程。

## 使用归档权重

在仓库根目录执行。安装脚本按本次 macOS arm64 环境写成，需要本机已有 uv、Python 3.11.14、curl 和 shasum。安装时联网，模型运行时可以断网。这里使用单线程 CPU，隔离目录实测约 364 MiB。其他平台的 PyTorch wheel 体积和依赖不同。

```sh
R=tests/native43/reference
E=evidence/native43/reference
D=$(mktemp -d)
nice -n 15 sh "$R/setup.sh" "$D"
(cd "$E" && shasum -a 256 -c checksums.sha256)
unset PYTHONPATH
export PYTHONHASHSEED=0 PYTHONNOUSERSITE=1 TMPDIR="$D/tmp"
nice -n 15 "$D/venv/bin/python" -B "$R/dream.py" rank "$E/model.pt" --leaves \
    < samples.txt > "$D/logp.txt" 2> "$D/time.log"
```

每行用空格分隔三个十进制整数 `x y f`，每 12 行一题。允许连续输入多题，忽略空行，末题不足 12 行时报错。每题输出一行，按 `* + - m n a x y 0 1` 排列自然对数概率。前三项是乘、加、减，随后是最大值、最小值、绝对值。十项分别取指数再相加为 1。省略 `--leaves` 时只返回前六项，保持其原始概率质量。值越大优先级越高。两个变量同为整数，原语法将变量概率均分，所以 x 和 y 的分值相等。

`time.log` 中的 `load_s` 从脚本启动后导入依赖计到权重加载完毕。`predict_s` 对逐题构造 Task、特征提取、生成语法、归一化和数值校验计时，排除等待 stdin 和写结果的时间。`total_s` 包括读取和写入，未计入解释器启动前的开销。用常驻进程连续输入多题即可分摊加载时间。不要把这些数值与包含编译、搜索或外部进程启动的整题时间直接比较。

## 从零复训

```sh
nice -n 15 "$D/venv/bin/python" -B "$R/dream.py" train "$D/model.pt" 314159 3072 \
    2> "$D/train.log"
```

归档中的 `model.pt` 只含这次自训的 PyTorch `state_dict`，共 16,113 个参数。另存了原训练日志与 SHA-256。上游仓库没有发现对应此整数语法的已训练权重。复训固定了 Python、NumPy 与 PyTorch 的随机种子，跨平台浮点差异仍可能影响结果。复核固定模型时应使用归档权重。

1. 从包含六个操作、常量 0 和 1、两个绑定整数变量的均匀语法抽样，程序类型为 `int -> int -> int`。每次从 2 至 5 均匀选择最大深度。独立抽取一个界限 3、9、31 或 99，在该界限的正负闭区间内均匀抽取 12 对整数。运行程序取得输出，若 12 个输出都相同则重新抽样。没有读取评测输入、题名或答案。
2. 每个抽样程序形成一个单解 Frontier。取 1,024 个这样的训练任务，沿用原作者的非上下文模型、双向 GRU（每向 32）、均值池化、64 维 tanh 隐层和语法输出层。唯一的特征适配是把每个整数变为带可选负号的十进制符号序列。训练调用原版 `RecognitionModel.train` 的向量化 Frontier KL 路径，学习率 0.001，单 CPU，在线 Helmholtz 比例为零。上游以步数严格大于上限为停止条件，此处传入 3,071 实际更新 3,072 步。
3. 推断由 `grammarOfTask` 产生语法，用 `Grammar.buildCandidates` 在两个整数变量的环境中归一化。夹在网络与搜索器之间的适配器只按约定顺序输出概率。模型看到的是十进制字符，训练采用 Python 整数运算。训练分布与实际评测分布的差异、合成任务数和模型规模均会影响结果。

## 上游来源与复验边界

官方仓库固定在 [ellisk42/ec 的 cb0e63f5](https://github.com/ellisk42/ec/tree/cb0e63f5c33cd2de360b791038b0f5272750270e)。实际调用的是原版 [识别模型和训练循环](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/recognition.py)、[语法采样与候选概率](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/grammar.py) 和 [Frontier](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/frontier.py)。安装脚本只下载所需的 11 个上游文件，并逐个校验 `upstream.sha256`。这些模块按 Python 命名空间包载入，跳过为历史 pickle 注册其他领域模块的上游 `__init__.py`。上游模块没有打补丁。依赖版本为本次实测环境，包含 PyTorch 2.2.2 和 NumPy 1.26.4，与论文时期的软件版本有差异。

单独的微型对照只能说明这份自训识别网络在给定搜索器中的表现。不能由此推断 DreamCoder 全系统的效果。完成复验、取走所需日志后，可删除自己创建的临时目录。
