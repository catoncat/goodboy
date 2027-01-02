# End-to-end discovery benchmark

Run here with an absolute executable path and a new output directory.

```sh
nice -n 15 python3 -B bench.py /absolute/path/to/goodboy run-01
nice -n 15 python3 -B bench.py /absolute/path/to/old/goodboy smoke-01 --snapshot
```

Default comparison uses the same annotated source for `goodboy release OUT [--discovery=source] APP.boy`. Build and warm up each once, then alternate five runs per version. `results.json` records compile wall milliseconds including linking, executable size, samples and medians. Speedup divides source median by default median. Both extra fields subtract source from default. One build is cache-sensitive.

Tiered water pricing, transit fares and RGB444 conversion cover 4096, 1440 and 4096 points. A fixed seed mixes each full domain with outside samples including per-axis limits and extreme values. Read counts and rows from stdin. Zero rounds checks each result against independent Python formulas. Positive rounds issue about 16 million calls with a rolling checksum verified by batch recurrence. Timing includes startup and I/O and excludes Python generation and checks.

The original snapshot needs `--snapshot` to remove annotations. See [snapshot.json](snapshot.json). An adapter compiling both sides without annotations verified pairing. Changing the outside water rate from 19 to 18 triggered the point check. The snapshot provides no discovery speedup result. The kit was built serially with -O0 frontend and libraries, and -O3 release applications.
