# Seven Goodboy 0.4 library clients

Checked `base64`, `bigint`, `csv` and its variant, `dates`, `digest`, `files` and `squeeze` retain stream parameters, rounds, I/O loops, codec checks, aggregation and results in entry code. [Bindings](../../stdlib/bind_library.c) reuse existing arithmetic, date, CSV, digest and compression libraries. `lcg_bytes(seed, count, multiplier, increment)` takes the high byte after each 32-bit state update with all parameters supplied by the caller.

- `str` supports zero bytes. CSV unquotes a private copy in place, rejects embedded zeros and returns an empty array at EOF. Exceeding the configured field count fails.
- `File` copies share position and closed state. Call `file_rewind` before switching modes. Line reading strips LF or CRLF, retains a final unterminated line and signals EOF only when another line cannot be read. Normal paths call `file_close` and check errors. Region cleanup closes abandoned temporary files.
- `huffman_unpack(block, limit)` bounds decoded bytes. A single-symbol alphabet uses the library's zero-length code and decodes to an empty string. The task still compares output with input.

## Squeeze ablation

Version 0.3 generated 2n high bytes in parallel and combined their high nibbles in checked pairs. A second pass and dynamic bounds checks might offset parallelism. The alternative combines two `draw` results immediately and appends one byte. Two other variants stage in `[u32]` before checking and packing each element.

On macOS ARM64 with Apple Clang 21 and `-O3`, the harness ran the complete task in process and reclaimed allocations after each call. Batches used 100,000 symbols and 24 standard seeds. Times are `clock()` CPU divided by 24. Four batches each ran forward and reverse. Checksums agreed across variants.

| Method | Median of eight batches, µs | Range, µs |
|---|---:|---:|
| 0.3 original | 784.3 | 722.5–1,003.5 |
| 0.4 stream then append | 1,312.5 | 1,182.5–1,621.4 |
| 0.4 direct generation and append | 1,130.8 | 1,112.4–1,146.4 |
| 0.4 stream to integer array | 992.8 | 929.5–1,201.6 |
| 0.4 direct generation to integer array | 1,121.1 | 1,091.0–1,134.6 |

[Direct generation and append](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/squeeze.boy) saved 2n bytes but remained slower than 0.3. Integer arrays needed another 4n bytes and winners differed by execution order, so the API stayed unchanged. Host load varied short end-to-end times more than tenfold. These CPU measurements only screen alternatives.

## Verification

```sh
python3 -B tests/v4_library.py build/goodboy --arena build/repos/leaderboards
```

The [independent client](../../tests/v4_library.py) checks strings with zeros, arbitrary LCG coefficients, empty products, leap days, negative dates, quoted multiline CSV and file boundaries. Both modes created 96 temporary files under a 32-descriptor limit, closing half explicitly and half through regions. Tests covered 12 runtime errors and 5 compile-time type errors. `--arena` adds upstream reference comparisons on 54 boundary and small cases, 72 timed inputs and 6 CSV variants.

The retained append version reran all seven original task tests in an isolated 0.4 kit. With ASan and UBSan, both build and release passed the client, error checks and 132 reference answers.

A later iteration used checked `bytes` generation for fixed-length outputs. The [Linux study](ablation.md) compares both. Current sources use the latter.
