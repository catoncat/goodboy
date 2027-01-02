# Binary message evaluation

The strong control uses a 42-byte `start.db` from 100 training tasks. In a prepared evaluation directory build it with `cc -std=c11 -O3 -DSTRATEGY='"strong.h"' driver.c -lm -o strong` and run `./strong start.db < stream.in`. The development files `dev.txt` and `new.txt` contain 92 and 120 tasks. Use only the first 12 rows of each 128-row block as input. Final tasks also expose 12 rows, with x and y in [−28,28] and outputs bounded by 1e9 in magnitude. Check the entire [−28,28]² grid independently.

## Receiver contract

Build a standalone C11 receiver using `cc -std=c11 -O3 receive.c -lm -o rx`. It may include `core.h` or `strong.h`. `./rx FILE` reads a binary message, possibly empty. Each 12-line stdin group contains triples `x y z`. Emit one line per task with a prefix expression or `?`, a space and the attempt count. Send traces to stderr.

Count candidate construction, search lookups, scoring and extra observations against 16,000 attempts per task. Record the counting rule, training cost, footprint and failures. Begin each process cold and keep test tasks independent. The receiver cannot use task IDs, hidden data, source, seeds or task-specific cases. A message may alter the search procedure. The baseline's 42 buckets are a separate control and cannot simply be supplied by the message.

## Controls and reproducibility

Compare `bytes.bin` with an equally long valid `random.bin`, a shuffled `shuffle.bin` and `empty.bin` under identical conditions. Document generation, receiver and message size, replay commands and a concrete case where the mechanism produced a new program or strategy. Runtime is offline native code without Python or learned network dependencies. The original local budget used one low-priority thread for about 6 minutes, roughly 60 CPU seconds, 160 MiB RAM and 40 MiB disk.

```sh
shasum -a 256 receive.c bytes.bin random.bin shuffle.bin empty.bin > freeze.sha256
```
