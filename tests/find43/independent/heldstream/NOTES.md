# Independent stream validation

Run these commands in this directory with the absolute path to the toolchain under test.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B test.py /absolute/path/to/goodboy
```

Each input line contains a decimal `u32` or a single `-`. Every edit produces the current total. The tests check appends, undo, empty undo, rewrites after undo and repeated events line by line. Both release modes use the same deterministic long stream of mixed events. An independent reference enumerates ordered position combinations with `u32` wrapping. The default mode also checks explanation output and longer histories, weighting runs of the same category by a binomial coefficient. Small examples cross-check the two Python algorithms.

Run `nice -n 15 python3 -B test.py /absolute/path/to/goodboy --snapshot` for the original snapshot. This mode replaces only `main` in a temporary copy and passes the current array to the original batch definition after each step. All three programs passed the small cases and long mixed stream on that snapshot. These snapshot checks cover the batch definitions only. The new `watch` path and its batch control require separate validation.
