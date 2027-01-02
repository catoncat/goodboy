# Learning sufficient state

The parcel example reduces three counters to one. Five other tasks yield provably minimal control states under a specific model of computation. Single-machine scheduling instead admits a six-slot recurrence. On new inputs only the banded-system speedup was consistent, while scheduling remained slower than handwritten code.

Representations and search procedures were developed using counterexamples. Frozen runs use only local code, without neural weights, cloud services or task-specific candidate solutions. The archive includes definitions, learners, judges, generated Goodboy source and failures. The experiments make no claim of mathematical novelty.

## Run an example

Use Python 3.11+ and a local C toolchain in the research archive root. Choose new output directories.

```sh
make -s -j2 kit
work=$(mktemp -d)
tools/goodboy-solve tests/parcels.future "$work/parcel"
printf '%s\n' '[{"weight":1},{"weight":3},{"weight":2}]' |
  tools/goodboy-future run "$work/parcel"
tools/goodboy-solve tools/remember/holdouts/last.py "$work/matrix"
printf '0\n2\n\n' | "$work/matrix/program"
```

Expected outputs are `[{"total": 16}]` and, separately, 0, 1 and 0. Each directory contains `program.boy`, a standalone executable `program` and the derivation in `state.json`. See generated [parcel](learned-parcels.boy) and [matrix](fresh-last.boy) sources.

The [driver](../../tools/goodboy-solve) uses natural-order integer elimination for ordered-pair contracts. For trusted local Python specifications it tries branching with block fusion, then a one-shot recurrence after budget exhaustion. Both can fail. Compilation or short-string validation errors stop execution. **Python specifications run with local privileges and may run twice on fallback.** The [CLI guide](cli.md) explains explicit methods and input formats.

## Which histories can be merged?

A history h with observable result F(h) may be merged with another only if present results agree and no legal future distinguishes them. For a stream that keeps an accumulated score separately, the controller only predicts increments.

```text
D(h, s) = F(h + s) − F(h)  mod 2³²
```

Equal D for all suffixes implies equal increments on the next symbol and equivalent successor histories, by splitting each suffix into its first symbol and remainder. A distinguishing suffix forces separate control states. Comparing complete histories also requires current scores because the empty suffix can distinguish them. Undo must enter the operation set whenever allowed.

The [parcel rule](../../tests/parcels.future) charges a × (b+1) for each earlier weight a and later weight b. The old representation retained only charges for actual future events. Subtracting the charge for a future 1 from the charge for a future 2 yields total weight. The runtime performs two updates.

```text
total += prior_weight * (weight + 1)
prior_weight += weight
```

The empty history and a single 1 cost zero but appending 1 gives 0 and 2. Histories `[1,3,2]` and `[2,1,3]` both cost 16 and weigh 6, making them indistinguishable under append. With undo, the shortest distinguishing sequence undoes once and appends 1, yielding 12 and 10. An undo stack is then needed.

[Bidirectional integer certificates](coordinates.md) check both information preservation and absence of unnecessary distinctions. Differential testing covered 5,461 histories and 4,005,540 continuation comparisons. Paired CPU ratios for column selection versus automatic parcels were 1.051× with append and 1.020× with undo. Natural elimination, row-GCD grouping and five candidate orders generated identical source. Even identical-source controls varied by about 2%.

In the [original invoice study](stability.md), only two of ten one-rate perturbations found 14 terms. Fixed-order integer elimination and the original column selection both obtained 14 on the original and all ten variants. Random search was unnecessary. Simple grouping also gives 12 terms for printing but can distinguish histories with identical futures after wraparound. Correct computation alone does not imply minimal state.

## Beyond charge matrices

Each round fixed code and budgets before independent tasks were opened. Authors provided direct definitions, reference machines and conventional Goodboy baselines. The learner saw only alphabet size, whole-string queries and acceptance or counterexamples. It had no task identity, reference state, transitions, algorithm names or timing. Proofs assume the supplied reference machine is correct.

| Round | New task | Outcome |
| --- | --- | --- |
| [1](cross.md) | Overlapping strings, connectivity under edge failure, scheduling | Removing accumulated scores solved the first two. Scheduling exceeded 256 states. A parenthesis counterexample exceeds fixed-size additive control. |
| [2](revision-results.md) | Minimum-energy inspection robot | The finite method found 24 states. Two symbols refuted the new scheduling recurrence. |
| [3](laws.md) | Nullity of a binary banded system | All methods failed. Relaxing limits established a minimum of 372 control states. The task then became development data. |
| [4](branches.md) | Dictionary code length for a three-symbol recorder | The new method found 359 states in 10,978 queries and 94 checks. The original table method needed 29,394 queries and 40 checks. |

### Learning where to split

The [table learner](../../tools/remember/learn.py) tests every history against the same suffixes. The [tree learner](../../tools/remember/tree.py) attaches distinguishing questions to branches. After a failed check, binary search between actual prefixes and model predictions localizes an incorrect merge. The affected leaf always splits. Other leaves first test at most one alphabet's worth of recent transitions and split fully only on disagreement. [Logs](branches.log) include near-budget failures.

| Method | System queries / checks | Compression queries / checks |
| --- | ---: | ---: |
| Full common suffix set | 40,000 / 26, exhausted | 29,394 / 40 |
| Split affected leaf only | 3,653 / 96, failed | 1,475 / 96, failed |
| Broadcast to all leaves | 40,000 / 61, failed | 26,158 / 84 |
| Test recent transitions first | 31,483 / 84 | 10,978 / 94 |

Each run allows 512 states, 100,000 state pairs per check, 40,000 distinct queries, 800,000 input symbols and 96 equivalence checks. Raising only the table query cap to 80,000 solved the system with 49,846 queries and 32 checks. The tree took 489 ms CPU versus 372 ms for that relaxed table. Compression used about 63% fewer queries but took 220 versus 199 ms. Query reduction matters most when individual queries are expensive.

### Six slots for scheduling

A maximum over candidate values first required 26 registers. A second representation tracks remaining rewards after skipping a prefix of future events. The [learner](../../tools/remember/delay.py) tests

```text
F(x + s) = max_j (B[x,j] + F(s[j:]))
```

Each observation bounds every constant above. If the upper envelope falls short, the entire formula family fails. Matching samples still requires independent validation.

Within this integer recurrence family scheduling needs at least six slots. One to six copies of symbol 5 all score 7. For each j from 0 to 4, a suffix of j+1 copies implies B[5,j] ≤ 0. With five slots the empty suffix then gives at most zero instead of seven. A six-slot program passed all reachable state pairs. Other algorithms may have different bit or register requirements.

In [round 3](laws.log), querying runs of 1–15 copies per symbol, the empty suffix and necessary extensions produced identical source in 547 strings and one check versus 187 strings and 26 counterexample-driven checks. Discovery CPU fell from about 648 to 223 ms. For inspection, F(3)=2, F(1)=0 and F(3,1)=3 contradict every width. Replacing maximum by minimum in the general register model reduced 21 registers to seven but still lost to handwritten code.

## End-to-end performance on fresh inputs

The [final run](fresh.json) used new data for known tasks. The fixed pipeline applies tree learning and block fusion, then constant-run recurrence synthesis at the state cap. It does not choose by timing. Baselines use Shift-And, bitset propagation, backward dynamic programming, two-endpoint shortest paths, rolling Gaussian elimination and direct dictionary lookup. [Long inputs](wide.md) revealed premature wrap in two baselines. Both now optimize in 64 bits before converting to 32.

On macOS ARM64 each task used three distributions, eight batches per distribution and five new inputs per batch. The 144 distinct input digests cover 41,957,960 symbols. Alternating paired processes included startup and all I/O. Outputs matched the definition and reference machine. Speedup is handwritten time divided by generated time, taking the geometric mean of three distribution-specific paired medians. Raw times are medians over 24 batches.

| Generated program | States or slots | Hand / generated CPU µs | CPU ratio | Wall ratio | CPU wins | Binary bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Banded system](fresh-last.boy) | 372 | 7,074 / 5,703 | 1.239× | 1.179× | 24/24 | 91,008 |
| [Minimum energy](fresh-transfer.boy) | 24 | 5,477 / 5,294 | 1.044× | 1.044× | 17/24 | 107,568 |
| [Overlapping strings](fresh-strings.boy) | 15 | 5,374 / 5,183 | 1.017× | 1.043× | 13/24 | 91,008 |
| [Connectivity](fresh-graph.boy) | 212 | 5,779 / 5,763 | 1.009× | 1.026× | 13/24 | 91,008 |
| [Recorder](fresh-application.boy) | 359 | 5,523 / 5,459 | 1.001× | 0.980× | 14/24 | 107,584 |
| [Scheduling](fresh-optimum.boy) | 6 slots | 5,532 / 6,203 | 0.915× | 0.914× | 5/24 | 74,480 |

System ratios were 1.290×, 1.244× and 1.185× across distributions. The recorder's earlier 1.028× disappeared with fresh inputs. Strings and connectivity each won only 13 pairs, close to noise. Six tasks share the discovery and proof process. They do not establish universal speedups, rule out overfitting or predict CompilerBench scores.

Successful commands took 0.68–1.28 s from Python startup through discovery, build and short-string checks, excluding scheduling's first failed attempt. Handwritten binaries used 74,480 bytes. Generated programs had median peak RSS of about 2.1–2.2 MiB. Build peaks were about 60–103 MiB. The table excludes build cost.

### Combining updates

The [block generator](../../tools/remember/laws.py) combines several symbols into one update. Two blocks can share a table when every starting state reaches the same destination for both and their score difference is constant over starts. A constant correction at block entry suffices. Verification covers every start and block. A single-step tail handles remainders.

For strings, 243 five-symbol blocks yield 90 classes and 1,638 table entries including tails. Inspection reduces 216 three-step blocks to 117 classes. Recorder pairs remain nine classes. The [ablation](laws.log) compares single steps, direct blocks and shared blocks. String ratios were 0.948×, 1.045×, 1.053×. Inspection ratios were 0.937×, 1.032×, 1.037×. Most gain comes from fewer serial transitions.

## Proof boundaries

The [independent verifier](../../tools/remember/replay.py) traverses joint states against the reference, checks each score increment and refines one initial equivalence class by output and successor until stable. All control states of the five finite programs are reachable and every pair has a distinguishing suffix. The 69,006 system pairs need at most six symbols and 64,261 recorder pairs at most four. The [log](replay.log) also checks the scheduling recurrence against an independent sparse implementation.

Minimality applies only to deterministic additive machines that read one symbol at a time and cannot read back the separate cumulative score. It implies no optimality in speed, bytes or other representations. Six recurrence slots and 372 control states measure different quantities. All-string proofs compare learned and reference machines. Direct definitions, references and compiler outputs rely on independent implementations and finite tests. Arbitrary Python, unbounded memory and other hardware are outside scope.

## Reproduction

```sh
make -s -j2 kit
sh tools/remember/archive.sh
python3 -B tools/remember/cli_smoke.py
python3 -B tools/remember/solve_smoke.py
```

Four protocol files contribute to the random seeds through the original manifest hashes. The [archive check](../../tools/remember/archive.sh) copies the current tools and results into a temporary directory, restores those four files from Git, verifies the certificates and recalculates the report. From an extracted research archive, pass the path to a full Goodboy clone as the argument to the script. The two smoke tests exercise eight methods, failure cleanup, automatic generation and source digests in temporary directories.

For new timings, extract the complete original snapshot into a disposable directory. The following commands overwrite results in that copy. Run serially, especially the slower 26-register construction.

```sh
work=$(mktemp -d)
git archive 379a6ac1a14ce31a1151812affc41975b1de5af6 | tar -x -C "$work"
cd "$work"
make -s -j1 kit
nice -n 12 python3 -B tools/remember/study.py test
nice -n 12 python3 -B tools/remember/second.py test
nice -n 12 python3 -B tools/remember/third.py test
nice -n 12 python3 -B tools/remember/fourth.py test
nice -n 12 python3 -B tools/remember/fresh.py test
```

Frozen manifests cover [round 1](cross-freeze.json), [round 2](revision-freeze.json), [round 3](laws-freeze.json) and [round 4](branches-freeze.json). Digests detect content changes. They do not prove chronology or isolation. Independent assessments shared a project under procedural separation. New definitions and reference machines can use the same entry points.
