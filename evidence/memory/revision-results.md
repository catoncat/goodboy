# Round 2: representing unfinished work

Single-machine scheduling exceeded 256 explicit states but fits six integer registers. This was a development problem. The only new task, rail inspection, refuted the entire delay family with a two-symbol example. Two more general methods passed inspection. Every successful generated program on these four tasks ran slower than its handwritten baseline after equal weighting of three input distributions.

## Experimental design

The [protocol](revision.md) classified scheduling, strings and graphs as development data. Inspection was independently held out. The [manifest](revision-freeze.json) records methods, budgets, tasks and the prior manifest digest. The [driver](../../tools/remember/second.py) verifies the manifest before loading tasks. Learners query whole-string scores and receive candidate checks without task identity, transition rules or baseline code.

| Task | Explicit states | General max-plus registers | Delay registers |
| --- | ---: | ---: | --- |
| [Inspection, held out](revision-transfer.json) | 24 | 21 | Refuted |
| [Scheduling](revision-optimum.json) | 256 cap | 26 | 6 |
| [Strings](revision-strings.json) | 15 | 15 | Refuted |
| [Graph](revision-graph.json) | 212 | 32 cap | Refuted |

Each task/method allows 40,000 distinct strings, 800,000 symbols, 96 checks and 100,000 product states per check. Capacity limits are 256 states, 32 general registers and 16 delay registers. Registers can take multiple values. Counts across columns do not directly measure memory. Hitting a cap establishes only that the search stopped.

## Deriving six registers

Explicit states distinguish future increment behaviors. The [general register learner](../../tools/remember/recurrence.py) takes pointwise maxima of biased future increments from existing histories and adds a register when a response remains uncovered. Scheduling required 26.

The [delay learner](../../tools/remember/delay.py) assigns registers to hypothetical suffixes. Let F(s) be the whole-string score. Removing j initial symbols gives s[j:], empty beyond the end.

```text
F(x + s) = max_j (B[x,j] + F(s[j:]))
```

Every sampled suffix bounds each bias above by min over s of F(x+s) − F(s[j:]). If some term reaches every target, try shorter widths and sparse covers before complete verification. A counterexample contributes all its nonempty proper suffixes. Scheduling grew from width one to six with 31 probe suffixes. Check 25 accepted the dense version. Check 26 independently accepted 11 nonzero or active biases.

### Forward scheduling

For inputs x = 0…5, rewards are R = [1,4,2,6,3,7]. Register v[j] stores the maximum reward already credited at job start with j occupied slots still ahead. Initially v = [0,−∞,−∞,−∞,−∞,−∞]. Update all registers from their previous values.

```text
h[0…5] = [v[1], v[2], v[3], v[4], v[5], −∞]
if x != 0 then h[0] = max(h[0], v[0])
h[x] = max(h[x], v[0] + R[x])
v = h
```

Existing work advances one step. Idle time permits skipping or taking work. Type 0 earns one immediately and leaves the next slot free, making skipping strictly worse. The final maximum includes unfinished jobs. The implementation uses signed 64-bit arithmetic with −2⁶⁰ for unreachable, truncating only the final result to 32 bits. The reverse implementation keeps six suffix values and requires the complete input line.

Counterexample guidance needed 187 strings, 756 queried symbols and 26 checks. Length enumeration and random seeds 0, 1 and 2 each exhausted 96 pass/fail checks. This advantage is specific to the development task.

## Why inspection refutes every delay width

The robot visits one eligible station per request in order at minimum energy. Observations give F(3)=2, F(1)=0, F(3,1)=3 and F(empty)=0. An empty suffix bounds every B[3,j] by two. With suffix 1, every truncation leaves either 1 or empty, both scoring zero. The right side remains at most two, contradicting three. The learner found the contradiction in 11 queries. Explicit and general methods passed in 1,249 and 2,565 queries.

## Certificates and costs

Subtract the current maximum from all registers and compare each step's increment separately. The verifier traverses reachable joint states with the reference, checking every symbol modulo 2³². The final sparse scheduling check expanded 15,111 pairs and 90,666 edges. The certificate establishes all-string equivalence against the reference. It excludes register minimality, compilation and handwritten baselines. Additional checks compare compiled code with the direct definition and reference on lengths 0–4, every nonempty prefix of three 261-symbol strings and long inputs.

Scheduling took about 2,801 ms CPU to learn general registers and 728 ms for delays. The latter checked 265,208 edges in total. Inspection took about 4 and 44 ms for explicit and general methods. Build values are single measurements. Runtime medians cover 24 runs including all I/O.

| Program | Build CPU ms | Bytes | CPU / wall µs | Handwritten / generated CPU |
| --- | ---: | ---: | ---: | ---: |
| Scheduling, handwritten eight-slot reverse DP | 89 | 74,480 | 5,194 / 6,163 | 1 |
| Scheduling, general | 162 | 91,008 | 7,074 / 8,116 | 0.7499 |
| Scheduling, six forward registers | 90 | 74,480 | 5,802 / 6,855 | 0.9207 |
| Scheduling, six reverse registers | 97 | 74,480 | 5,860 / 6,893 | 0.9081 |
| Inspection, handwritten endpoint minima | 90 | 74,480 | 5,490 / 6,618 | 1 |
| Inspection, explicit | 104 | 74,480 | 5,924 / 7,135 | 0.9194 |
| Inspection, general | 138 | 74,496 | 6,572 / 7,502 | 0.8183 |

On macOS ARM64, median peak RSS was 2,144 KiB throughout. Each of three distributions reused six lines totaling 304,944 symbols for eight alternating runs after warm-up. Ratios use the geometric mean of paired medians by distribution. Forward scheduling gave 1.0707, 0.8166 and 0.8925. These repeated runs share data. For strings the explicit and general ratios were 0.9557 and 0.7952, and explicit graph code scored 0.9886. See the [full log](revision.log).

**Integer boundary failures.** Both handwritten programs accumulated u32 before optimization. For 2,147,483,647 copies of 1, scheduling returned 4,294,967,292 instead of zero. For 715,827,883 copies of 05, inspection returned 1 instead of 4,294,967,294. [Boundary checks](wide.md) used closed forms, periods and the critical final step. Original timings covered at most 89,131 symbols per line and did not trigger these errors.

## Read-only replay

Regenerate the summary from the root. Compared with the [log](revision.log), only the progress lines marked `begin` are absent.

```sh
python3 -B tools/remember/second.py report \
  evidence/memory/revision-transfer.json evidence/memory/revision-optimum.json \
  evidence/memory/revision-strings.json evidence/memory/revision-graph.json
```
