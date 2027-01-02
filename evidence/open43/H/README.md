# Eight-switch bank H

The solver receives a single-device interface and budget. Source, tables, families, ordering and checks remain with the evaluator. Reset between devices. For an adaptive trajectory shared across budgets, lock predictions at 24, 48 and 96 readings to prevent later information from changing earlier results.

## Interface

Use the Python 3.11+ standard library. Importing does not generate tasks. Generation uses no external files, network or cross-task state.

```sh
shasum -a 256 -c freeze.sha256
python3.11 -B author.py
```

After `from author import tasks`, `tasks()` returns 96 ordered `(family, table)` pairs, 24 devices per family numbered from 0. For x from 0 to 255, switch i is `(x >> i) & 1`. The reading `table[x]` is independent of query order. The four labels have no common ordering.

## Mechanisms

Each family uses six mechanisms with four devices each. An independent deterministic byte stream chooses parameters, wiring, polarity and code permutations. Candidates losing required inputs or with overly skewed readings were excluded during design. Devices are generated independently.

- **Delta** splits flow into two channels, varying leakage, pressure differences, synergy, overload, distance from design point and bottlenecks. Increasing both flows can reverse the measured trend.
- **Reef** observes occupancy on an irregular connected graph. Readings depend on largest component, phase boundary, internal bonds, one growth step, isolated points or neighboring capacity. Equal occupied counts can differ.
- **Drum** starts each query at a fixed position. Switches select mechanical actions in hidden order. Reflections, saturation, skips, rotations, local swaps and locks can fail to commute or erase earlier actions.
- **Relay** combines two sensors with a separate interlock that flips, swaps or rewrites outputs. Some interlocks affect a tiny input region.

The first two families divide distinct physical levels near quartiles without separating ties. The last two read discrete states directly. No per-point random answers or solver-driven filtering were used. Difficulty under a finite budget was unmeasured.

## Checks

Running `author.py` reproduces `validation.txt` apart from interpreter version. A switch matters if any of its 128 edges changes the output. The active-edge difference rate is the fraction of changing pairs over relevant switches.

Alongside exact deduplication, compute the mask weight and number of changed inputs for every nonzero flip mask on active dimensions. Sort those pairs and append sorted output frequencies. The 96 signatures differ, excluding duplicates under rewiring, polarity reversal or output relabeling. The ordered dataset digest hashes the concatenation of the ASCII family name, a zero byte and 256 reading bytes for each device. `freeze.sha256` covers the source separately.
