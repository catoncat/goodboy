<img src="design/goodboy-preview.png" width="110" alt="Goodboy">

# Goodboy

**Intelligence, compiled. 将智慧编译下来。**

Goodboy is a small, statically typed language with a C11 backend. Write ordinary programs, derive updates from batch computations, or describe when an action is justified and let the compiler work out what to ask. The compiler and generated programs run offline. This is the 0.4.3-dev research tree.

[English guide](GUIDE.md) · [语言说明](LANGUAGE.md) · [研究路线](DISCOVERY.md) · [实验记录](RESEARCH.md) · [怎样复核和贡献](CONTRIBUTING.md)

## 一条面包，两份承诺

阿棠答应把面包留给阿岚。小满赶着上船，想买最后一条。店主知道架上还剩什么，却不知道小满愿不愿换成杂粮卷，也不知道阿岚现在还需不需要。该先问谁？

[![潮汐面包房，切换居民视角，重放不同选择的两天](evidence/quay43/preview.png)](evidence/quay43/harbor.html)

**[下载离线回放](https://raw.githubusercontent.com/catoncat/goodboy/main/evidence/quay43/harbor.html)** 后保存为 HTML 并用浏览器打开。也可以直接打开仓库中的 `evidence/quay43/harbor.html`。它包含 9 个开局、4 种做法和 4 个视角，所有事件都出自编译后的 Goodboy 程序。试试「第二封信」，看店主会不会记住上次真正接通的电话。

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

作者只写行动的条件和询问的代价。编译器在所有仍然可能的情形中检查行动，并按预算选择下一问。地点经验、顾客行为和库存属于[小镇程序](examples/quay.boy)。同一语法在另一份[天文台程序](examples/observatory.boy)中安排观测。两者都能在没有模型的情况下运行。[模型接入与小镇实验](design/QUAY.md)另有可选的实时咨询入口。

## 快速开始

需要 POSIX shell、Make 和支持 128 位整数的 C11 编译器。构建和运行下面的应用不需要 Python、联网或模型账号。

```sh
make -s -j1 kit
printf '2 + 3 * 4\n' | build/goodboy run examples/calc.boy
printf '0 0 0 3 2\n0 0 0 3 3\n0 0 0 3 6\n' | build/goodboy run examples/observatory.boy
sh tools/quay43/demo.sh
```

望远镜有一台仪器失联。给同一个观测站 2、3、6 个时间单位，它会返回 `?`、`?locked`、`?clear`。分别表示先停下、询问是否跟踪锁定、询问天空是否晴朗。用 `build/goodboy check --explain examples/observatory.boy` 查看编译器建立的表。运行测试和打包另需 Python 3.11 或以上版本。

## 研究怎样走到今天

| 问题 | 代码、反例与复验 |
|---|---|
| 可以用哪些数学性质消掉工作？ | [原生编译、库和性能消融](evidence/v42/README.md) |
| 哪些过去会影响未来？旧记录改错了呢？ | [推导状态](evidence/memory/README.md) · [增量更正](design/EDITS.md) |
| 把学习器冻结，经验能否迁移到第 101 题？ | [多组无模型试验](evidence/learn43/README.md) · [第三方地图](evidence/transfer43/README.md) |
| 遇到看不懂的机器，怎样设计观察？ | [主动询问](evidence/open43/README.md) · [程序推导](evidence/find43/README.md) |
| 只给约束和目标，如何行动？ | [行动计划](design/ACTION.md) · [积累练习](design/PRACTICE.md) |
| 什么变化不影响答案，却能推翻旧经验？ | [八轮之后反而丢了一题](evidence/invariant43/README.md) · [反例与只重练的对照](evidence/refine43/README.md) |
| 什么时候值得询问，怎样留下有用的记忆？ | [编译器独立验收](tests/decide43/README.md) · [面包房、顾问与反例](evidence/quay43/README.md) |

研发阶段使用 Astra Max 探索策略，冻结后单独检验程序本身会做什么。失败和误判随原始结果保留。部分识别与搜索工具仅支持特定的有限问题空间。此处的研究记录按主题从原有材料整理提交，提交时间对应归档日期。历史版本及比赛用代码可查[已有标签](https://github.com/catoncat/goodboy/tags)和 [Goodboy 参赛目录](fighters/goodboy)。
