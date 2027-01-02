`hidden.py` 提供 `tasks()`。每次调用均从独立的 Python 公式按约定顺序生成新表。设计及核验过程未使用求解器或成绩反馈。

在交付目录的上一级执行以下命令，将 `SNAPSHOT` 替换为原版工具链快照目录。

```sh
(cd outputs && shasum -a 256 -c freeze.sha256)
nice -n 15 python3 -B outputs/check.py SNAPSHOT
```

已通过结构、各参数有效性、全表去重和全域核对。测试仅去掉发现标注并给各函数改名以便合编，使用原版前端及运行库逐点执行。临时文件在 `work/` 下自动清理。
