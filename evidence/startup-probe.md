# Rechecking startup latency

2027-01-01, Debian ARM64 VM on Apple M4, pinned to virtual CPU 1. The earlier twofold gap did not reliably recur. The existing driver stayed in place.

Official `engine/clock.c` launched a fresh process, sent `mix 2774813107 50` and checked first answer `4b52a0a6` and exit status. Both complete entries were statically linked. After warming files, 128 rounds randomized four path conditions with ABBA or BAAB chosen randomly per condition. Each cell summarizes 256 independent first-response measurements in μs. All conditions had median peak RSS of 908 KiB.

| File condition | Project app | TAS | Median paired difference | 95% interval |
|---|---:|---:|---:|---:|
| Run original directly | 151.27 | 153.04 | −5.42 | −8.67 to −1.08 |
| Equal-length paths, one copy each named app | 153.69 | 153.88 | −1.99 | −7.62 to 1.38 |
| Hard links to those copies, both named tas | 152.48 | 148.90 | −0.02 | −4.17 to 5.19 |
| Fresh copy each time | 165.42 | 166.02 | −0.36 | −2.56 to 2.52 |

For each quartet subtract the mean of the two TAS responses from the project's pair mean. Take the median across quartets. Intervals use binomial order statistics assuming independent groups without multiple-comparison correction. Copying occurred outside timing. New files may still hit page cache. No system-wide flush was performed. One host cannot predict official ranking.

Another 96 groups randomized which program ran first and started each five times consecutively to approximate competition sampling. Medians of five-run medians were 137.92 and 141.79 μs. Group ratios ranged from 0.425 to 2.420. The project took more than twice TAS time twice and TAS exceeded twice the project time once.

Rebuilding both programs from the same 24 task sources compared standard I/O with buffered read, manual hexadecimal conversion and write. Both passed the full unit suite. Across 64 original-path rounds the paired difference was 2.03 μs with interval −1.83 to 6.46 μs. The experimental driver was excluded.

[Paired records](startup-pairs.csv) store times and peak memory in launch order. Each row starts and ends with the program named by first, placing the other in the middle. Final compares app and tas. Final-driver compares driver and raw. [Five-run records](startup-bursts.json) use nanoseconds.

Supply timer and program paths in a writable temporary directory. The script cleans up its test copies.

```sh
taskset -c 1 python3 /src/tools/startup_probe.py /fast/clock /last/app /fast/tas --cycles 128 --out probe.json
taskset -c 1 python3 /src/tools/startup_probe.py /fast/clock /last/app /fast/tas --cycles 96 --bursts --out bursts.json
```

Original SHA-256 digests

- app `091f9dcad6682561f79f23efe31fe0c4b375085c0b7fbe33cd2b03f1689cf7fd`
- tas `5a1613a9d539544a6709ffde7f24da597d90d0a0dec90620907020f183ce2be5`
