# Goodboy 0.4 source cost ablation

Only ordinary and variant CSV, parse and Markdown programs changed. Starting with archived 0.4 three-round measurements, upstream `engine.code.measure` recalculated source costs. Projections follow the single-round TAS 7 anchor in `tools/v4_report.py`, freezing the other five axes. Version 0.3 entered the same field separately. These projections are unofficial.

| Variant | Raw tokens | Compression ratio | Changed tokens | Projected score |
|---|---:|---:|---:|---:|
|0.3|6308|2.680|434|83.002|
|0.4|7671|3.269|598|82.370|
| Container table, pair |7625|3.254|518|82.538|
| Tags per line, more |7557|3.254|504|82.577|

- The preferred `tools/expression41.patch` uses a small Markdown container table. Ordinary input needs lists, the variant adds tables. Containers open or close only on style changes. A vocabulary selects headings without substring offsets.
- The alternative `tools/expression41-small.patch` constructs tags per line and compares strings. This shorter source was slower locally on Markdown.
- Both initialize fields from a fixed CSV vocabulary. For missing row numbers the variant maintains a suffix hash and multiplier in order, then joins the city-total prefix hash. This saves n temporary slots while still producing and parsing all CSV rows.
- Parse returns value and position at one recursive exit. The variant handles division by zero there and propagates errors up the stack. Change counts fell from 242, 88 and 97 to 184, 86 and 77.

The isolated macOS 0.4.0-dev toolchain passed 108 ordinary and 117 variant upstream oracle comparisons in build and release. Alternating batches used 3000 Markdown blocks and 4000 parse terms repeated 40 times. After warm-up, eight batches each shared startup across six independent seeds. Median paired child CPU speedups for Markdown and parse were 1.023× and 1.000× for pair, 0.946× and 0.998× for more. Candidates faced the baseline in different batches. Concurrent load and sample size limit precision. Small gaps need retesting and CSV was untimed.

Run `python3 -B tools/expression41.py path/to/fighter` on any complete entry for source measurement and projection. Use `python3 -B tools/expression41_check.py path/to/fighter` to check correctness. Other changes in the entry contribute to projected costs.
