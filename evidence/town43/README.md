# Changing a rule on a running ledger

Four edits passed their correctness checks on the first attempt. None changed the observable behavior within one second of receiving the requirement. The first new bill appeared at 12.42 seconds. Once a patch existed, the median compile, restart and replay times ranged from 308 to 355 ms.

## Reproduce the change

```sh
make -s -j1 kit
printf 'grace\n+\n' | sh tools/town.sh
```

Each of three households initially owes ten credits. The first line selects `old`, `grace`, `scale` or a trusted local policy file. The second line chooses whether to donate a loaf to a shelter. The [driver](../../tools/town.sh) compiles the selected policy with the [simulation](../../examples/town.boy), restarts at settlement and replays the event journal. It stops if the ledger before the change differs. This procedure requires the original events.

## Two policies, two representations

The [task specifications](requests.json) describe the changes. Each policy was implemented independently as a function body and as a bounded minimum. Both used the same runtime, world and signature. The variants had no access to reference code or acceptance tests. Each cell below represents one attempt to modify an existing program.

Policy A allows five days of grace, or twelve in hardship cases. Each started five-day period thereafter costs one credit. Volunteers pay half, rounded up. The principal caps the fee. The [46-byte predicate](variants/a_min.boy) uses principal `b`, age `d`, hardship flag `p`, volunteer flag `r` and candidate fee `n`.

```text
n == b || d <= 5u + 7u * p + 5u * n * (1u + r)
```

The first acceptable fee in 0..10 either reaches the principal or covers the elapsed days. This single inequality implements both roundings in the [direct function](variants/a_body.boy). Policy B uses a [quadratic threshold](variants/b_min.boy) or a [loop](variants/b_body.boy). Both predicates passed the existence check for every input. Both retained sequential search.

| Variant | Original request bytes | Edit bytes | With wrapper | Written | Compile and link | New bill | Checked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A, function | 1,191 | 134 | 180 | 11.00 s | 124 ms | 12.42 s | 12.49 s |
| A, predicate | 1,121 | 46 | 142 | 12.53 s | 160 ms | 13.41 s | 13.48 s |
| B, function | 1,165 | 156 | 202 | 12.49 s | 118 ms | 12.91 s | 12.98 s |
| B, predicate | 1,095 | 76 | 172 | 11.08 s | 133 ms | 13.90 s | 13.98 s |

[Timings](times.json) include request startup and tools. The file timestamp precedes the atomic rename. A receiver polled every 15 ms and queued all four [variants](variants/) for serial compilation and verification. The B predicate arrived at 11.08 s but only entered the queue's processing stage at 13.48 s. The first A run spent about 1.28 s starting and replaying. Input byte counts are historical UTF-8 measurements before editing the published descriptions. They exclude service overhead.

The shared world used 2,413 bytes, the original policy 91, the driver 1,452 and the independent Python harness 7,293, plus the compiler, libraries and system C toolchain. Each variant was checked on all 11 × 32 × 2 × 2 inputs and 24 scenarios covering six histories and four operations. A changed 900 fees and B changed 1,000. Both counts refer to just two rule changes. [Reload samples](reload.json) include five fresh builds after a warm-up for each variant.

## Why the balance is insufficient

```sh
printf 'grace\n-\n' | sh tools/town.sh 'ac.............................b.'
printf 'grace\n-\n' | sh tools/town.sh 'ab.............................c.'
```

Both runs reach day 30 with no stock or cash and balances of 10, 10 and 10. The latest borrower differs. Under A the fees become 5, 0, 4 or 5, 3, 0. Both runs produce six loaves but leave five or four credits respectively.

No deterministic function of the old balances alone can recover both answers. A 33-byte journal of purchases and day changes preserves the missing age information. The driver rejects balance-only input. It cannot detect an event that was never logged.

## One external decision

The [pending ledger](pending.txt) was sufficient to request a single [donation decision](vote.txt) with no permission to change the program. The one-byte answer took about 10.37 seconds. Replaying it [reduced stock](acted.txt) from six to five and preserved cash and debt.

Run `python3 -B tests/town43/replay.py` to check the patches, journal, outputs and both donation choices offline. The script can remeasure reload latency. The original request latencies are historical observations.
