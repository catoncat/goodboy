# Offline synthesis of deferred charges

**Research only, excluded from Goodboy 0.4.2.** This macOS ARM64 experiment generates standalone Goodboy source from a binary function. It is measured separately from [ranking during generation](live.md). There was no CompilerBench match or score projection.

On the league problem introduced in round three, guided search eliminated all per-event residual corrections at proposal **32**. Six streams excluded from selection ran in one process. The resulting program beat histogram and random search in all 12 paired rounds with CPU speedups of **1.397×** and **1.218×** respectively. A later check found a simpler method. Any of the 64 columns as reference directly produces the same decomposition. The league problem admits substantial simplification, but search is unnecessary here.

## Task, controls and freeze order

Each line contains events from 0 to 63. A pure Goodboy function `charge(a: u32, b: u32) -> u32` must return 0 through 65,535 on every pair. Event a precedes b. Repeated codes count as separate occurrences. The target is

```text
M[a,b] = charge(a,b)
total = Σ(i < j) M[event[i], event[j]]  mod 2^32
```

Compile and execute the input function on **all 64 × 64 ordered pairs** and compare with an independent Python implementation. Search sees this matrix but receives no answers for long streams. Candidates must reconstruct the matrix exactly. Unsigned wraparound may implement subtraction. The generated `.boy` program reads fresh event streams and does all computation without Python, a search process or training data.

- `pairs` enumerates ordered event pairs for short-input checks only. Using this quadratic baseline would exaggerate gains.
- `hist` fills a 4,096-entry charge table at startup and maintains 64 counts per line. On each event b it first adds the products of past counts and corresponding charges, then increments b. This is already linear in stream length. Unless stated otherwise, speedups compare with `hist` in the same session.
- `random` and `guided` share representation, correctness constraints and 144 proposals each per round. Random selection has the complete algebraic solver. Only selection of the next step differs. CPU budgets vary, as does work per proposal across rounds. `previous` reuses the prior calibrated non-histogram source unchanged.

| Freeze | Search engine | New task | Earlier tasks |
|---|---|---|---|
| [Round 1](offline-freeze.json) | [discover.py](../../tools/raw42/discover.py) | [Invoice recognition](../../tools/raw42/mystery.py), [radio interference](../../tools/raw42/mystery2.py) | Initial controls |
| [Round 2](second-freeze.json) | [reinvent.py](../../tools/raw42/reinvent.py) | [Circular venue advertising](../../tools/raw42/mystery3.py) | Revisit the first two tasks under a new representation |
| [Round 3](third-freeze.json) | [defer.py](../../tools/raw42/defer.py) | [Chess league](../../tools/raw42/mystery4.py) | Revisit the first three tasks and keep prior winners |

The manifests record engine and generator SHA-256 digests. Task constants come from a seed derived from the first engine digest. Subsequent rounds reuse definitions. The fourth task appears only in the third manifest. Revisited failures count as development checks.

Each round verified short streams pairwise and removed slow `pairs`. Six calibration rounds on four uniform random streams selected programs by median process CPU. The first 64 bits of a digest of selection and build records seeded six nonuniform streams of varying length. After one warm-up per binary, 12 rounds alternated a shuffled order with its reverse, checking every output. Report medians of the 12 within-round baseline/candidate CPU ratios. Times include startup, table construction, input, computation and output. Input plans and digests vary. Compare controls within each session.

## Round 1. Compressing history into sums

For an exact factorization `M[a,b] = Σ uₖ[a] × vₖ[b]`, each b needs only the preceding prefix sums of `uₖ` multiplied by `vₖ[b]`. Update sums after charging to avoid charging an event against itself.

The [searcher](../../tools/raw42/discover.py) starts from an unresolved row or column and uses integer row operations to find a product term eliminating that column. Retain up to 16 terms. Random tries one direction per step and guided up to five, favoring columns with large total error or few nonzeros, then considering distinct residual rows and columns, coefficient bit lengths and work. The generator tries bit-field expressions before table lookups. Calibration requires exact reconstruction of all 4,096 charges.

| Task | First exact proposal, random / guided | Calibration choice | Held-out CPU speedup | Wins |
|---|---:|---|---:|---:|
| [Invoice](mystery.log) | 64 / 70 | [guided0](mystery.boy), 14 terms | 1.046× | 9/12 |
| [Radio interference](mystery2.log) | Neither found a solution | [hist](mystery2.boy) | 1.000× | Baseline |

The [invoice run](mystery.json) used 145.47 ms guided search CPU and 146.12 ms random. Guided used fewer terms but found its first solution later. The chosen source totaled 43,746 bytes and the executable grew from 74,480 to 91,008 bytes. The unselected guided1 achieved 1.074× on held-out streams. Selection stayed frozen. Both [radio searches](mystery2.json) exhausted 144 proposals without a solution under this representation and budget.

## Round 2. Separating state size and access count

Radio charges depend on channel distance, amplitude thresholds and local overload. An event can touch few of many states. The [new searcher](../../tools/raw42/reinvent.py) normalizes residual rows by gcd and sign and rebuilds a direction dictionary after subtracting each term. Guided favors directions shared by many unresolved rows. Random samples unresolved rows. Each row votes for integer multiples and stays unchanged when too few entries vanish. Transposition can put sparsity on reads or updates.

Allow up to 32 terms and at most 12 accesses per event on the sparse side. The other side may visit every state. Offline cost is state count plus three times maximum sparse accesses. Each method sends up to two candidates for compilation.

| Task | New representation | Calibration choice | Held-out CPU speedup | Wins |
|---|---|---|---:|---:|
| [Invoice](second-mystery.log) | Neither found a new solution | [previous](second-mystery.boy) | 1.051× | 11/12 |
| [Radio](second-mystery2.log) | Exact at random 18, guided 16 | [guided1](second-mystery2.boy) | 1.201× | 11/12 |
| [Advertising, new](second-mystery3.log) | Neither found a new solution | [hist](second-mystery3.boy) | 1.000× | Baseline |

The [radio winner](second-mystery2.json) maintains 16 states, reading two on the sparse side and updating 16 on the other. Random0 achieved 1.257× on the same held-out streams versus guided1 at 1.201×. Guided and random search CPU took 123.00 and 119.82 ms. [Invoice](second-mystery.json) still benefited from its previous program. [Advertising](second-mystery3.json) combined circular distance, brightness difference and quadratic compensation, exceeding what search found under these limits. Baseline and earlier candidates remained available.

## Round 3. Charging only order-sensitive terms on arrival

Both prior rounds settled all charges against history on every arrival. Only a final line total is observable. Terms invariant under swapping events can instead be computed from final counts. The [third searcher](../../tools/raw42/defer.py) tests the following identity.

```text
M[a,b] = p[a] + H[a,b] + R[a,b]
H[a,b] = H[b,a]
```

- `p[a]` depends only on the earlier event. Add its historical prefix sum to the total on each arrival, then update the prefix.
- Symmetric `H` needs only final counts. Distinct codes with counts c and d contribute `c × d` pairs. One code with count c contributes `c × (c−1)/2` pairs. Halve an even factor before 32-bit multiplication to avoid dividing after wraparound.
- Only residual `R` requires immediate corrections. For every remaining asymmetric pair retain the difference in one direction. Join odd-degree vertices to a temporary vertex and orient closed paths to balance corrections across codes with at most 32 each. Verify every matrix entry before code generation.

With initial `p` all zero, retaining all required corrections already computes exact answers. Thus `first = 0` means **exact at initialization**. Online corrections can still be nonzero. Minimize maximum corrections read, total asymmetric edges and nonzero labels. For a chosen a each b votes for `M[a,b] − M[b,a] + p[b]`. Both methods accept only improvements in agreement. Random samples a uniformly. Guided selects high disagreement and avoids the 48 most recently attempted vertices.

| Task | Guided maximum corrections / edges | Calibration choice | Held-out CPU speedup | Wins |
|---|---:|---|---:|---:|
| [Invoice](third-mystery.log) | 20 / 912 | [guided0](third-mystery.boy) | 1.081× | 12/12 |
| [Radio](third-mystery2.log) | 28 / 1,792 | [previous](third-mystery2.boy) | 1.190× | 11/12 |
| [Advertising](third-mystery3.log) | 14 / 768 | [guided0](third-mystery3.boy) | 1.223× | 12/12 |
| [League, new](third-mystery4.log) | **0 / 0** | [guided0](third-mystery4.boy) | **1.397×** | **12/12** |

The prior [invoice](third-mystery.json) solution gave 1.042× in the same session. The guided [radio](third-mystery2.json) candidate achieved only 1.111×, retaining round two's program. For [advertising](third-mystery3.json) random also achieved 1.218× with identical correction width and edge count. These results alone do not establish a better vertex-selection heuristic.

### Why all league corrections disappear

The [league](../../tools/raw42/mystery4.py) has 64 venues on an 8 × 8 grid. Later teams visit all earlier teams. Each match costs 317 plus 24 per grid step. A river can be crossed only at bridges on rows 2 and 5 costing an extra 17 or 68. Westbound entry alone adds 93.

The minimum route fee from distance and bridge cost is symmetric. Asymmetry comes entirely from bank direction. The [generated code](third-mystery4.boy) labels west 0 and east −93, encoded as `4294967203u` in `u32`. Subtracting the earlier venue's label leaves every pair symmetric. The event loop adds the prefix to the total, adds the label to the prefix and increments the venue count. Final settlement still processes 64 diagonal terms and 2,016 distinct venue combinations. **Zero corrections leave online work**, and fixed settlement can dominate short inputs.

The [search trace](third-mystery4.json) starts with 32 × 32 = 1,024 asymmetric edges. Guided proposals 30, 31 and 32 left 124, 63 and 0 respectively. The best random candidate required at most 16 corrections and 1,024 edges. Both ran all 144 proposals even after the first zero.

The six frozen test streams had lengths 15,913, 36,691, 41,803, 67,407, 73,809 and 108,233, totaling 343,856 events. Inputs include many teams sharing a few venues and registrations grouped by neighborhood. Values are process medians except for the two paired columns.

| Program | CPU μs | Wall μs | Peak RSS KiB | Binary bytes | hist / candidate CPU | CPU wins |
|---|---:|---:|---:|---:|---:|---:|
| hist | 8,701 | 10,022 | 2,256 | 74,496 | 1.000× | — |
| random0 | 7,824 | 9,059 | 2,272 | 91,008 | 1.109× | 10/12 |
| guided0 | 6,276 | 7,579 | 2,256 | 74,496 | **1.397×** | **12/12** |

Median paired `random0 / guided0` ratios were **1.218×** CPU and 1.203× wall, both 12/12 wins. The wall ratio for `hist / guided0` was 1.311×. Dividing column medians gives another statistic. In three short-stream validation rounds guided0's median CPU of 1,591 μs exceeded hist at 1,282 μs. Long-input results may not transfer to short streams.

### Development cost

Random and guided league searches took 37.46 and 41.83 ms CPU. Building the matrix extractor and four candidates cost 662.97 ms CPU total. Hist, random0 and guided0 took 112.96, 209.59 and 133.21 ms. The remainder covered extraction and short-stream pair enumeration. Six calibration rounds used another 102.02 ms. The 1.397× ratio excludes these costs. Input and reference generation in Python, warm-up and other research costs also remain outside the total. Reuse generated code for the same charge function. Reverify on changes.

## Independent checks and a counterexample

The [review script](../../tools/raw42/offline_check.py) verifies three engine digests, four task generators and nine selected sources, then rebuilds each. Each receives 4,105 requests covering all 4,096 event pairs, 8 independently generated and pairwise evaluated streams and 135,791 identical events to test diagonal handling and unsigned wraparound. [All nine passed](offline-audit.log).

A [post-freeze sensitivity test](offline-robust.json) varied only the league search seed. Guided first removed all edges at proposal 32 for every seed. Random did so 0/32 times. Median maximum corrections were 16 random and 0 guided, at 30.99 and 42.18 ms median CPU. These are 32 searches on one problem.

To test whether search was necessary, choose any reference venue r and set `p[i] = M[i,r] − M[r,i]`. If directional differences equal `q[i] − q[j]` this gives `q[i] − q[r]`, a constant shift that preserves symmetry. Check `M[i,j] − p[i] = M[j,i] − p[j]` entry by entry. **All 64 reference columns passed.** This deterministic shortcut was proposed and verified after inspecting the winner. It explains the search result and gives a cheap first attempt for future tasks.

## Follow-up CLI

[goodboy-discover](../../tools/goodboy-discover) packages the results in a local tool developed after the three frozen comparisons. It retains hist, tries a constant program for an all-zero matrix and otherwise constructs labels directly from column 0. Guided deferred search runs only if exact symmetrization fails. Nonzero matrices also try the first two guided generators. Candidates pass exhaustive ordered pairs and short-stream checks, then compete on three streams for six calibration rounds by median CPU. Four fresh streams run eight validation rounds.

Run at the research root with a nonexistent output path. This tool compiles and runs the supplied source. Use only trusted pure functions without `main`. It checks output count and range. Enumeration alone cannot prove absence of side effects.

```sh
make -j1 kit
lab=$(mktemp -d)
tools/goodboy-discover tests/league-cost.boy "$lab/league"
build/goodboy release "$lab/solve" "$lab/league/solution.boy"
printf '04\n40\n00\n' | "$lab/solve"
```

Each line is one stream. Each event occupies one byte **48 + event value**, in the range 48 through 111. The three lines encode (0,4), (4,0) and (0,0) and should print 619, 526 and 317 on separate lines. Counts reset per line. Generated `solution.boy` compiles independently. The `trace.json` file includes source digests, search traces, candidate sources, calibration and held-out results.

The [league CLI record](cli.json) selected direct with paired CPU speedup 1.384× and 8/8 wins. Generated source differed from round three guided0 only by a comment. Executable SHA-256 digests agreed on the same machine. Different streams and round counts preclude interpreting the difference as a speed change. Other [CLI attempts](cli.log) are also excluded from the three-round study.

## Recalculate and rerun

These commands read the archive to recalculate nine comparisons and paired league ratios and verify proposal 32, the 64 columns and the later binary digest.

```sh
E=evidence/v42
python3 -B tools/raw42/discover.py report "$E"/mystery*.json \
    "$E"/second-mystery*.json "$E"/third-mystery*.json
python3 -B - <<'PY'
import json
from pathlib import Path
from statistics import median
def load(name):
    return json.loads((Path('evidence/v42') / (name + '.json')).read_bytes())
record = load('third-mystery4')
attempts = record['search']['guided']['attempts']
assert next(i for i, row in enumerate(attempts, 1) if row[4] == 0) == 32
runs = record['blind']['runs']
for metric in ('cpu_us', 'wall_ns'):
    for name in ('hist', 'random0'):
        ratios = [a[metric]/b[metric] for a,b in zip(runs[name], runs['guided0'], strict=True)]
        print(metric, name, median(ratios), sum(x > 1 for x in ratios), len(ratios))
r = load('offline-robust')
assert r['guided']['first'] == [32]*32 and r['random']['first'] == [None]*32
assert r['anchor'] == [0]*64
assert load('cli')['programs']['direct']['binary'] == record['artifacts']['guided0']['binary']
PY
```

The following commands rebuild or retime into a new directory. Round two and three scripts read prior winners in `evidence/v42` to reproduce controls. Digests include build records. Reruns may change calibration choices and stream seeds. Keep the archive for independent recalculation.

```sh
make -j1 kit
R=tools/raw42
E=evidence/v42
out=$(mktemp -d)
for name in mystery mystery2; do
    python3 -B "$R/discover.py" "$name" "$out/$name.json" "$E/offline-freeze.json"
done
for name in mystery mystery2 mystery3; do
    python3 -B "$R/reinvent.py" "$name" "$out/second-$name.json" "$E/second-freeze.json"
done
for name in mystery mystery2 mystery3 mystery4; do
    python3 -B "$R/defer.py" "$name" "$out/third-$name.json" "$E/third-freeze.json"
done
python3 -B "$R/offline_check.py" "$out/offline-robust.json"
```

Results apply to 64 symbols, a pure charge depending only on two event codes, chronological pair sums and one final total per line. Larger domains increase enumeration and final settlement cost. Exact output after every event invalidates the deferred-settlement premise.
