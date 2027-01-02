# Markdown rendering ablation

On 2027-01-01, an Apple M4 hosted a Debian ARM64 VM running Racce 0.1.0 release builds with GCC. Both variants generated the entire Markdown document, parsed the text into complete HTML and computed a checksum. The retained variant allocated two buffers using grammar bounds, wrote bytes directly and advanced via the end pointer returned by `word_into`.

| Implementation | Run 1 | Run 2 | Run 3 | Run 4 | Median ms | Median peak RSS | Job tokens | Change tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Incremental Buf calls | 0.8251 | 0.8008 | 0.8073 | 0.8061 | 0.8067 | 904 KiB | 687 | 179 |
| Direct writes | 0.5565 | 0.5635 | 0.5530 | 0.5495 | **0.5548** | 904 KiB | 738 | 169 |

Direct writes cut job time by 31.2%, added 51 source tokens and saved ten change tokens. Run two ABBA sequences. In each, official `engine/clock.c` repeatedly sent 24 inputs of 3,000 blocks for at least 0.13 seconds. Take the second-half median in milliseconds. Cores were unpinned. Every output matched the [published answers](https://compilerbench.github.io/leaderboards/data/numbers.json). Both variants used the `aux.ra` body of `word_into`, renamed to avoid a legacy symbol collision. Counts cover only the two Markdown files and exclude shared helpers.

A preliminary four-round screen used 0.08 seconds and the older library. Medians were 0.872 ms for the baseline, 0.853 ms with reserved Buf capacity, 0.790 ms with bulk plain-text copies and 0.618 ms for direct writes. Compare only within that screen because the helper changed.

## Capacity and validation

- A phrase has at most ten six-letter words and occupies at most 109 source or 199 HTML bytes. Heading and newline bring the source limit to 114 bytes per block. List items, newline and group tags can add 21 HTML bytes.
- The changed version allows three columns. Each row needs up to 3 × 109 + 11 = 338 source bytes and 3 × (199 + 9) + 10 + 17 = 651 HTML bytes, allocated as 656. Group tags spanning rows count in their group. Convert block count to unsigned 64-bit before multiplying and adding one terminator. The maximum 32-bit count fits ARM64 `size_t` and `ptrdiff_t` after scaling.
- GCC and TinyCC each passed 144 original and 126 changed cases. The retained implementation also passed macOS Clang ASan and UBSan. Both sets include 96 random and 24 boundary cases. Python `random.Random(1701)` draws `getrandbits(32)` then `randrange(160)`. Boundaries pair seeds 0, 1, 9, 2026, 2774813107 and 4294967295 with block counts 0, 1, 2 and 40. Original cases add 24 full official inputs. Changes add three official cases and 3,000-block inputs for 0, 137 and 4294967295. Official `engine.oracle` generated additional expected values.

## Historical reproduction

These commands target the original Racce checkout with its ARM64 toolchain and official timer. The current tree uses different entry paths and file extensions.

```sh
mkdir -p build/markdown
/kit/racce release build/markdown/app fighters/racce/jobs/aux.ra fighters/racce/jobs/markdown.ra
python3 -c 'for i in range(24): print("markdown", 2774813107 + i * 7919, 3000)' > build/markdown/questions
/fast/clock build/markdown/questions .13 40 10 build/markdown/errors -- build/markdown/app
```

Original SHA-256 `dea710088b180ea93a18863c89a74d4a1a6dae7e8b1f80eeb86f333dfd0ab474`. Retained SHA-256 `7c1018f2bfb3385b473cd22a1c9a379ef53bfd037146ad3ebd8c1dc7d7ed8b93`.
