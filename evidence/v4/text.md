# Goodboy 0.4 checked text programs

The five normal programs and the three changed programs use checked Goodboy. Arithmetic reads the expression anew in each round with recursive descent. The VM assembles text and dispatches every instruction, with its top two stack values in registers. Markdown builds a full document and renders it into a separate HTML buffer. Regex searches the full generated text with a compiled pattern. JSON serializes, then consumes the complete document with the schema in the application.

The new standard library bindings expose ASCII whitespace splitting, bounded byte search, byte patterns with earliest nonempty match endings, and a shared JSON cursor. JSON string lengths count decoded UTF-8 bytes. The cursor reads a NUL-terminated copy and rejects embedded raw NULs. Quoting can escape NULs in a Goodboy string. The cursor primitives cover lexical operations, with callers responsible for punctuation and structure.

## Checks

Run in a research checkout with the CompilerBench repository at `build/repos/leaderboards`.

```sh
python3 -B tests/v4_text.py build/goodboy --arena build/repos/leaderboards --study
python3 -B tests/vm3.py --compiler build/goodboy
python3 -B tests/vm3.py --compiler build/goodboy --sanitize
```

An isolated text-only 0.4 host kit on Apple M4 passed the following checks.

- Each of the debug and release builds matched 230 ordinary answers and 72 changed answers. These include the 120 full-size archived answers in `evidence/v3/v7.json`, 14 tiny or change fixtures and 168 extra questions evaluated by the independent upstream Python oracle.
- Frontend checks passed with an unavailable C compiler. The standalone text client covered slices, binary strings, shared cursors, quoting, surrogate pairs, nullable regex rejection and uninitialized handles. It checked 12 failure paths per build and three type mismatches. Use `--api-only` without a fighter checkout.
- Release and ASan/UBSan each matched 240 VM answers across the two original programs and 20 alternate programs, including deep stacks, branch targets, memory access and rotate counts outside 0–31.

## Word placement

A new buffer per generated word adds allocator traffic. Regex can emit directly into the text, while JSON can keep one shared buffer for names and tags and still pass every string to the quoting routine. The study restores the per-word implementation in temporary files and checks both outputs before reporting timings.

Apple M4 host release builds, median child user plus system CPU in ms/request. Each trial uses the same 18 fresh seeds at published sizes, one discarded batch and eight measured batches per arm, alternating order. Startup and I/O are included. The machine was shared with other builds.

| Job | Per word | Shared | Change |
| --- | ---: | ---: | ---: |
| regex 20000 | 6.2193 | 4.9469 | −20.5% |
| json 5000 | 4.0934 | 4.1081 | +0.4% |

A first separate trial gave −19.9% and −5.1% respectively. Regex improved in both trials. The JSON timing was inconclusive. Its shared storage removes the buffer object and backing allocation for each word.

A small separate comparison against the archived 0.3 host kit found regressions after switching to fully checked programs. Each arm ran one warm-up batch and four alternating measured batches of seven fresh seeds at published sizes. All outputs agreed. Median CPU ms/request went from 6.42 to 16.10 for parse, 7.81 to 10.04 for VM, 3.11 to 3.58 for Markdown, 5.57 to 5.69 for regex and 4.99 to 5.34 for JSON. A next experiment should isolate the cost of bounds checks and recursion in the parser. These local CPU measurements cannot predict official leaderboard placement.
