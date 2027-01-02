# Learning only how to allocate the search budget

The first version lost task 122 on the 120-task feedback set when replay displaced useful search. This revision removes the code library. A 42-byte snapshot contains one saturating count for each of 42 classes. It cannot recover a particular task, variable orientation or solution.

Successful proofs contribute local operation events only. Buckets distinguish operators, use of both variables, constants, zero and whether absolute value wraps an extremum. Each bucket saturates after 6 occurrences. Selection occurs at query time. Deduplicate basic operations and absolute values on the current 12 rows. Rank by length, zero constants, variable-only primitives and learned bucket support. Pair the top 26 with each other. Other terms can still combine with a single variable. Cold starts use the identical scorer with zero support everywhere. Neither task IDs nor training progress switch solvers.

Try squares, doubling and absolute values on preliminary results. Opposites share a hash key. Two lookups using the sum and difference of target and operand cover four sign combinations, followed by verification. Extrema use 12 conflict bitsets for coverage. Multiplication uses quotients and zero trials. Charge 1 per seed, construction and evaluation, ranking score, joint column compatibility score, inverse lookup or bitset partner query. Hit construction adds 1. Indexing, deduplication and sort comparisons create no candidates. The cap is 16000. Failed updates do no search.

## Development results

`practice.py` verifies 128 points on development tasks only. Two runs agreed on all 340 answers, statuses and attempts.

| Group | Pass | Wrong | Abstain | Attempts | Query CPU µs |
|---|---:|---:|---:|---:|---:|
| Course |95|2|3|314524|14040|
| Cold |102|1|17|761530|33869|
| Learned |105|1|14|705735|33120|

Tasks 102, 125 and 178 changed from skipped to passing the sample check. All apply absolute value to shifted terms. No previous passes were lost. Task 120 still predicted −9 at (−5,26) against −11. Both conditions had 91 tasks with earlier full-grid reference programs. All agreed on 3249 points per task. The three new gains had no such references. Counts inherit biases in how the solver expresses its course solutions.

## Ablations and replay

Versioned source, per-task CSVs and timing logs are under records. broad scored 95 without learning. Frequency alone in shape dropped 96 to 93. Finer classes still fell from 99 to 97 when rare doubling was displaced. diversity preserved priority for variable-only primitives and moved 99 to 103. sign merged opposite indices for 102 to 105. opt computed base columns directly and queried short partners early. Correct counts were unchanged and learned attempts fell from 807199 to 705735. widen added one slot, kept accuracy and increased attempts to 731136. The frozen version uses opt.

Run inside the original second directory.

    shasum -a 256 -c freeze.sha256
    nice -n 15 python3 -B practice.py > results.csv
    nice -n 15 cc -std=c11 -O3 records/check.c -o work/check
    nice -n 15 python3 -B records/check.py results.csv | nice -n 15 work/check

The final two lines audit comparable tasks offline. The policy has no access to feedback. Original full-domain checks are in `records/grid.csv`.
