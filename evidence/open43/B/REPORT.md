# Retaining parts of a refuted hypothesis

The entire solver is in `policy.py`. Every call starts empty. Import generates only device-independent cube constants. The policy has no external model, network, trained weights, random source, timer or persistent state.

## Inference and measurement

If two readings differ at inputs with difference mask d, every compatible support m satisfies `m & d != 0`. A 256-bit integer removes all conflicting masks simultaneously. Apply this separately to the complete output, low bit, high bit and their XOR to search alternative output coordinates. Among equally small supports prefer greater coverage.

Other completions include Boolean polynomial elimination by degree, weighted sums modulo 3 or 4, count partitions with input flips and integer intervals. Unequal readings in one count bucket eliminate the partition permanently. Estimate compatible models by term count, partition size and missing cells. Cost scales, truncation and acceptance thresholds are heuristic.

One revision subtracts the affine background of each output bit and finds the smallest coordinate subcube containing all equal residuals. Reject it if a counterexample is inside. Otherwise flip individual switches around exceptions to test extent. A second strips a constant parity half-space from the current region and recomputes support on the remaining points. Local coordinates can thus change with evidence.

Start with 16 fixed probes. Refit at 16, 20, 24, 34, 42, 48, 64, 80 and 96. Prioritize bisection at jumps, residual boundaries and allegedly irrelevant switches. Other probes distinguish near-cost hypotheses predicting different tables or fill several partitions. A fixed hash order supplies further exploration. Batch counterexamples take effect at the next refit. Each note gives the new hypothesis, previous-batch errors and distinct-table competitors. Masks are hexadecimal. Condition strings record successive parity branch masks.

## Acceptance and limits

The expected payoff 5p−4 breaks even at 80% whole-table correctness probability p. Sample accuracy is no estimate of p here. Acceptance requires sufficient structural evidence and no near-cost disagreement. Early errors, rare readings and simple binary formulas can trigger abstention. Constant observations always do. Adaptive probes are dependent on past predictions.

Changing any single unmeasured cell preserves the query history. The development distribution determines these numbers. At 96 probes, singleton flips gave 99.6% unseen accuracy but only 4/10 exact tables. No random table was exact. Branching had 1 and 2 false acceptances at early checkpoints. Other seeds also produced false acceptance at 96.

## Validation

Seed 49031 generated 10 devices in each of 20 development families after the rules were fixed. No independent author data was used. See `validation.txt`. The unseen denominators per device are 232, 208 and 160.

| Probes | Exact | Unseen | Correct accepted / accepted | Abstain | Score |
|---:|---:|---:|---:|---:|---:|
|24|89/200|82.6%|50/51|149|46|
|48|148/200|92.3%|129/131|69|121|
|96|176/200|95.9%|161/161|39|161|

Local low-priority single-threaded Python 3.14.7 averaged 7.689 ms CPU per device. The code uses 3.11 syntax and built-ins without a separate 3.11 run. A stress test repeated 124 devices twice to check unique probes, checkpoint timing, types, consistency and trace determinism. Import wall time was 0.04021 s, mean CPU 8.247 ms, maximum 24.097 ms and peak RSS 20,267,008 bytes, including callback checks. See `stress.txt`.
