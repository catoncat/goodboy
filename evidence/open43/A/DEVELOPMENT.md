# 开发记录与复跑

1. initial.py 随机顺序加最小一致投影。baseline.txt 的 88 台在 24 次误采信 9 台，得 −23。常量与稀有例外难区分，撤掉常量采信。
2. design.py 贪心设计前缀。v2.py 引入位图、多种分组与代数补全。种子 248 的 176 台在 96 次全对 151 台。规则覆盖和联合翻转仍有漏解。
3. v3.py 加入平移闭包、纯色区域剥离、例外探测和连续二分。同集 96 次全对 157 台。stress-v3.txt 显示近似仿射和相互遮挡的稀疏区域使得分降至 −5。
4. policy.py 尝试按颜色包围面重建优先级、圆周偏移约束和单点仿射修复，收紧早期采信。压力集 96 次得 18。保留所有负分项。
5. passive.py 只关闭自适应选点。种子 248 的同一批 88 台，24、48、96 次整表正确数从被动 44、60、64 提到主动 49、73、79。对应得分从 7、47、54 提到 9、58、67。

在 outputs 内逐行运行。测试器按时间点检查协议，表中 use/bad 是采信数与其中错误数。

```sh
nice -n 12 python3 -B -S bench.py initial 248 4
nice -n 12 python3 -B -S bench.py v2 248 8
nice -n 12 python3 -B -S bench.py v3 248 8
nice -n 12 python3 -B -S bench.py passive 248 4
nice -n 12 python3 -B -S bench.py policy 248 4
nice -n 12 python3 -B -S stress.py policy 867391 10
nice -n 12 python3 -B -S check.py
shasum -a 256 -c freeze.sha256
```
