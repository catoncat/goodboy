# End-to-end first-match comparison

Run here with a new output directory, a Goodboy build supporting `first` and Python 3.9+ with the standard library. The manual snapshot run checks the measurement process only.

```sh
nice -n 15 python3 -B measure.py /absolute/path/to/goodboy results
nice -n 15 python3 -B measure.py /absolute/path/to/goodboy smoke --manual
```

- Minimum cartons, earliest in-phase departure and first savings target month each cover 2,048 points checked with ceiling, modular difference and integer square root. Test solvable and unsolvable inputs beyond the domain. Both modes record missing-solution and zero-division rejections, expected at `x=3`. Inspect `*.stderr` for exact text. The script checks rejection and nonempty diagnostics.
- Alternate two paired release builds per application on identical source. Record compile time, binary size and separate `--explain` output. Shuffle full domains reproducibly and test early hits such as small orders. Warm up one pair and time six alternating AB/BA pairs including process startup, input, computation, output and exit.
- Pass record count and rounds as arguments and one line of numbers on stdin. Zero rounds prints individual results. Positive rounds use a position-weighted sum to rotate the next start and print a checksum. Python checks rotation and recurrence. Replay `results/transit.source 2048 384 < results/transit.full.in`.
- `report.json` holds raw nanoseconds, order, median paired ratio and range. Source/default below 1 means the default is slower. Keep losses and unoptimized cases. Short tasks are startup-sensitive and two builds give only indicative overhead.
