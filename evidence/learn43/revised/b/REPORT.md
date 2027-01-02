# Transfer from marginal statistics

First-pass full-grid results in failures.csv gave 84 cold and 85 learned. Group H broke even, gaining 155 and losing 129. The second version stores no expressions, columns, examples or task IDs. A 516-byte snapshot maintains eight marginal histograms of nonleaf intermediates in verified solutions. Features include sign, rows matching target magnitude or divisibility, scale gap, squared correlation, variable and constant usage, multiplication and piecewise operations. Failed solutions contribute nothing. Current candidates provide background frequencies. Rank by products of smoothed frequency ratios, interleaving the original order to limit displacement. Empty scores tie.

| Local 128-point check | Correct | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| Course |95|2|3|274352|
| Cold |103|1|16|863408|
| Learned |104|2|14|859466|

Task 217 newly passed. Task 218 went from skipped to wrong and 120 failed both conditions. The selection set informed debugging and counterexample inspection. These numbers are not directly comparable to first-pass full-grid results. The small gain needs independent replication.

## Development

hist1 gave 92→94. hist3 broadened pairing and exhausted the budget for 90→90. hist6 added elimination over a small-integer polynomial basis and adjusted search for 101→100. hist7 interleaved candidates for 103→103. hist8 increased learned weight and added an error. hist9 kept three scores for 103→101. hist10 gave 102→104. hist11 shortened the unfiltered opening to recover 103 cold. Versioned h, csv and log files remain. General solver changes account for most gains.

Both conditions share hashed complements, divisibility filtering, extremum coverage bitsets, absolute projection lookup and elimination. Charge construction and evaluation, feature scans, ranking, partner search, hit verification, projection indexing and mask matching separately. Elimination charges basis columns, columns processed in each round and coefficient tests. Floating point proposes only. Integer verification covers every row. The cap is 16000. Only validated derivations contribute to learning.

Run `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > repeat.csv`. A new process loaded end.db in replay.csv and reproduced all answers, verdicts and attempts.
