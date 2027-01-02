# Snapshots ablation

2027-01-01, Debian ARM64 VM on Apple M4, one virtual CPU pinned with `taskset -c 1`. Racce 0.1.0 built only this job with the GCC backend of `/kit/racce release`. TAS 5.114.514 used the full entry. This local short run cannot substitute for 15 official rounds.

The retained variant path-copies on insertion, shares untouched subtrees and retains all earlier roots. It checks capacity once for the whole path before insertion. A single thread interleaves up to eight queries to overlap memory latency. Each query begins at the requested historical root and folds results in input order.

Official `engine/clock.c` repeated 24 inputs of size 10,000 for at least 0.30 seconds per round. Four rounds alternated forward and reverse order. Values are second-half median latency in milliseconds and median peak RSS without subtracting startup. Every response matched the [official answers](https://compilerbench.github.io/leaderboards/data/numbers.json).

| Implementation | Round 1 | Round 2 | Round 3 | Round 4 | Median | Peak MiB | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 1.8870 | 1.9126 | 1.8993 | 1.9796 | 1.9059 | 2.064 | 395 |
| TAS | 1.4608 | 1.4613 | 1.4745 | 1.4402 | 1.4611 | 1.375 | — |
| **Retained** | 1.0455 | 1.0446 | 1.0237 | 1.0419 | **1.0432** | 2.250 | 480 |

Time fell 45.3% versus original and 28.6% versus TAS at the cost of 85 additional tokens and about 0.19 MiB peak memory over original. Tokens use official `engine.code.tokens(bare(path))`.

Initial screening ran forward and reverse for at least 0.12 seconds each. Reserving space alone took 1.9008 ms, a request arena 1.7598 ms and reservation plus interleaving 1.2067 ms. One capacity check per path gave 1.1694 ms with ordinary allocation and 1.0329 ms with the arena. Inferring the next copied edge from consecutive indices shrank nodes from 12 to 8 bytes and peak RSS to 1.500 MiB, but latency rose to 1.2851 ms and source to 593 tokens. That variant was dropped.

Linux TinyCC development and GCC release passed 152 extra `engine.oracle.answer` inputs. macOS Clang ASan and UBSan passed these and 24 full-size cases. The old implementation mistook key 0 for the end of lookup, returning `00000000` for `snapshots 2110910666 1`. The retained implementation first visits the root and returns `000c9c2a`.

To generate these 152 additional inputs, add the official checkout to `PYTHONPATH` and run the following. The output works directly with `app --test`.

```python
import random
from engine import oracle

rng = random.Random(19013)
sizes = [0, 1, 2, 3, 4, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 100, 321, 647, 1024, 4095, 4096, 4097]
cases = [(s, n) for s in (0, 1, 4294967295) for n in sizes]
cases.extend((rng.getrandbits(32), rng.randrange(256)) for _ in range(70))
cases.extend((rng.getrandbits(32), 10000) for _ in range(6))
cases.extend((rng.getrandbits(32), n) for n in (20000, 32768, 70000))
cases.append((2110910666, 1))
for seed, n in cases:
    q = f"snapshots {seed} {n}"
    print(q, "0x" + oracle.answer(q))
```

Recheck the retained version from repository root in the same environment.

```sh
mkdir -p build/snapshots
/kit/racce release build/snapshots/app fighters/racce/jobs/aux.ra fighters/racce/jobs/snapshots.ra
python3 -c 'for i in range(24): print("snapshots", 2774813107 + i * 7919, 10000)' > build/snapshots/questions
taskset -c 1 /fast/clock build/snapshots/questions .30 24 30 build/snapshots/errors -- build/snapshots/app
```

Original SHA-256 `182931195880cceda778b098aec2b378ca0e66c2e5dbab82aae11d3f540646db`. Retained SHA-256 `df0667bb252de21a01ecd9122d46e84cfe2247dc20b99dfae02ac4982def53ca`.
