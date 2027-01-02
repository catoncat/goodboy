# Goodboy 业务用例

每个文件单独编译。无参数时演示域内和越界调用，也可按下表连续传入多组十进制 u32，每组输出一行。

| 文件 | 参数顺序 | 结果 |
|---|---|---|
| bikeshare.boy | 分钟、抵扣券数 | 单车费用（分），每开始一刻钟收 65 分，封顶 520 分 |
| warehouse.boy | 通道、货架、层 | 库位编码，非法位置返回 65535 |
| printshop.boy | 小、中、大海报数量 | 油墨总毫升数按 u32 回绕后，向上取整到 250 ml 罐数 |
| helpdesk.boy | 工单数、坐席数 | 负载等级 0 到 3，零坐席时短路保护除法 |
| roster.boy | 日序号、班次 | 每天四班，班次计数按 u32 回绕，九组轮值，非法班次返回 0 |
| museum.boy | 星期、小时、人数 | 周一为 0，周三最后一小时免费，闭馆时返回 0 |

在交付目录运行，参数可为 goodboy 可执行文件、所在目录或含 build/goodboy 的目录。

```sh
nice -n 15 python3.11 -B check.py /path/to/goodboy
nice -n 15 python3.11 -B check.py /path/to/original/goodboy --strip
shasum -a 256 -c freeze.sha256
```

默认保留契约。原版 Goodboy 0.4.3-dev 快照自测使用第二条命令，仅在临时副本移除 discover 和 over。六个程序的 run 与 release 各自通过 Python 手写公式核对，覆盖域内全部 11,624 点和域外 237 点，另核对了无参数 run 示例。原版自测未验证发现优化。
