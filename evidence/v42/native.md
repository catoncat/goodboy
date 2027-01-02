# Incremental linking for development builds

[Raw samples](native.json) used Debian trixie ARM64, GCC 14 and libtcc. Only [native.c](../../compiler/native.c) changed in 0.4.1. Neither kit had precompiled projects. Each round interleaved two compilers and two builds, changed numbers and verified all executable outputs. After warm-up, 16 pairs measured child CPU including compiler startup, reading, full checking, compilation and output. Application startup and tests are excluded. The leaderboard measures end-to-end wall time separately.

| Same program and input | 0.4.1 median μs | New linker median μs | Median paired speedup | Wins |
|---|---:|---:|---:|---:|
| Two-file CLI, first build | 3558.5 | 3405.0 | 1.052× | 16/16 |
| Same after edit | 1684.5 | 638.5 | 2.558× | 16/16 |
| 25 files from 0.4.1, first build | 7402.5 | 7093.0 | 1.050× | 16/16 |
| Same after edit | 3444.5 | 2179.0 | 1.587× | 16/16 |

## Reuse

The frontend already separated integer values and use sites. Even with unchanged references, TinyCC reread the object, parsed decimal integers and linked from scratch. The new first build links a complete ELF, allocates contiguous initialized integer storage and writes all checked integer bits. The cache keeps machine code and runtime references while omitting the pool.

Debian TinyCC merged a named section into ordinary data. Querying the pool address after file output returned null. The final method reads the exported `gb_literals` object symbol from the new file, converts the section address to a file offset and requires an exact size match. Section tables can have only four-byte alignment, so reads copy into naturally aligned structures.

Every edit still receives full lexical, syntax and type checks. Cache keys compare the entire generated module including references, toolchain identity and installation path byte for byte. A new proof or different code changes the module and triggers a full build. On a hit the driver writes prefix, current pool and suffix in order and atomically replaces the executable. Builds do not depend on the previous output. Use caches only in trusted local projects. They are unauthenticated. Release builds bypass this path.

## Correctness and reproduction

[Linux tests](native-check.log) covered 21 rebuilds, 7 old programs after failure, two moved outside the project, spaces in paths, zero literals, multipage pools, relocated tools, unrelated files and symbolic links. [native42.py](../../tests/native42.py) also compares warm builds bytewise against clean builds of identical sources in a new directory. The driver and frontend [passed](native-ubsan.log) layout and incremental tests with GCC UBSan. System libtcc and generated applications were uninstrumented.

```sh
python3 -B tests/incremental41.py "$NEW"
python3 -B tests/native42.py "$NEW"
python3 -B tools/native42.py --original "$OLD" --current "$NEW" --jobs "$JOBS041" --out /tmp/layout-new.json
python3 -B tools/native42.py --read evidence/v42/native.json
```

OLD is the original 0.4.1 native development driver. For a single-change ablation, rebuild NEW with only that driver replaced. JOBS041 is the 0.4.1 entry jobs directory. `GOODBOY_PACK=0` removes transient release optimizer unpacking. Local load and filesystem behavior affect short-run absolute times.
