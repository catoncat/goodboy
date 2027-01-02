# Big integer operand shape and output

The [checked job](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/bigint.boy) still generates both factor sets and exact products, computes `a * (b + 1)`, emits all decimal digits and runs FNV-1a byte by byte. Only the [big integer library](../../stdlib/library.c) changed. Selection uses no task, seed, benchmark size or factor value.

## Equal work estimates, different outcomes

The following inputs all contain 50,176 limb pairs. Direct convolution accumulates four rows together. Padded Karatsuba equalizes operand lengths first. The adaptive version uses actual limb counts.

| Limb counts | Four direct rows | Padded divide and conquer | Adaptive |
|---|---:|---:|---:|
| 224 × 224 | 12016 ns | 10633 ns | 10711 ns |
| 112 × 448 | 11656 ns | 33281 ns | 11664 ns |
| 56 × 896 | 11680 ns | 102422 ns | 11844 ns |

M4 with Clang -O3. Nine rounds rotate the three methods with 128 convolutions per round. Values are median process CPU. [Raw measurements](big-shape.csv) and [program](../../tools/big41_shape.c) include a 32 × 32 control. Independent term-by-term multiplication verifies every column. The full task also includes carry and decimal output.

For balanced inputs, saving about a quarter of the subproducts pays for computing half sums. Padding overwhelms the benefit for very uneven lengths. Divide and conquer requires a long side at most 1024 limbs, a short side at least 48 and strictly over two thirds of the long side, plus room for the shifted cross term. The threshold 48 is empirical and CPU-dependent.

## Exactness

Each limb holds 8 decimal digits. Four-row accumulation accesses each interior column once and handles three columns at each boundary separately, avoiding out-of-range padding reads. Balanced multiplication computes the low product, high product and product of half sums. Subtracting both earlier products yields the cross term. Carry follows complete reconstruction.

- At length 1024, round each half up to a multiple of 4. At most five recursion levels keep summed limbs at or below `32 * 99999999`, within unsigned 32 bits.
- Intermediate cross terms can overflow unsigned 64 bits. Arithmetic modulo 2⁶⁴ still reconstructs each column. Its exact pre-carry bound is `1024 * 99999999²` and remains below 2⁶⁴ with carry.
- Longer inputs propagate carry every 1024 rows including normalized remainders from the previous batch. Decimal formatting splits eight-digit limbs into two four-digit groups and emits digit pairs with padding, skipping excess leading zeros. Zero still emits one character.

[Independent full-digit checks](../../tests/big41.py) cover empty products, zero, maximum 32-bit factors, squaring an aliased operand, carry chains, unequal lengths and adjacent threshold values. Ordinary and ASan/UBSan runs each passed 364 cases and 1,820 complete decimal strings up to 32,808 digits. [Digit logs](big-digits.log) and [client logs](big-library.log) include reference checks for both build modes.

## Whole-task ablation

Link identical Goodboy sources to five library variants. Sample five new seeds per size and randomize program order for seven rounds after warm-up. Python integers independently verify each result. Values are median child CPU μs per request including amortized startup. Speedup is the median of seven paired ratios.

| Factors × rounds | Old | Without digit pairs | Without four-row accumulation | Without divide and conquer | New | Old / new | New wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| 31 × 40 | 1233 | 1318 | 1172 | 1220 | 1174 | 1.028 | 4/7 |
| 101 × 19 | 1566 | 1446 | 1444 | 1546 | 1619 | 1.013 | 5/7 |
| 200 × 40 | 3436 | 2877 | 2967 | 2863 | 2805 | 1.189 | 7/7 |
| 257 × 24 | 3839 | 3199 | 3491 | 3165 | 3015 | 1.257 | 7/7 |
| 431 × 11 | 4236 | 3021 | 3124 | 3057 | 3044 | 1.388 | 7/7 |
| 903 × 3 | 3341 | 2310 | 3109 | 2389 | 2321 | 1.458 | 7/7 |

Small inputs showed no reliable gain. Both 101-factor groups reversed direction between aggregate medians and paired comparisons. For 200 factors, removing divide and conquer gave a paired ratio around 0.995. Karatsuba alone cannot explain the improvement. Larger inputs suffered more from removing four-row accumulation. An independent [Linux ARM64 test](big-linux.log) at the same public size saw 1.84× paired speedup and 10/10 wins. Absolute CPU times cannot be combined across machines.

## Reproduction

```sh
python3 -B tests/big41.py
python3 -B tests/big41.py --sanitize
python3 -B tools/big41.py --read evidence/v41/big-mac.json
make -sj1 kit
python3 -B tools/big41.py --baseline dist/goodboy-0.4.0-dev.tar.gz --out /tmp/big41-local.json
cc -std=c11 -O3 -Wall -Wextra -Werror -Istdlib -Iruntime tools/big41_shape.c stdlib/core.c -o /tmp/big41-shape
/tmp/big41-shape
```

The [whole-task script](../../tools/big41.py) accepts `--baseline` pointing to the [public 0.3 library.c](https://github.com/catoncat/goodboy/blob/325b281cab5050e1462957d8e2158fa9d59aa315/stdlib/library.c), byte-identical to the preceding 0.4 development kit. Original SHA-256 was `f28b7b090bb607a253cee30a6190f9d7d220df0e721c41142ac2ae8c04c6235a`.
