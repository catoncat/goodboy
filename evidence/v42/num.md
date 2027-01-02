# Prime sieving and object dispatch

## Selection

In the [exploration log](num-screen.log) base denotes the old version. Randomize program order, use identical random requests and compare outputs. Apple Silicon Clang measurements used child CPU with one warm-up and five retained rounds per size. Batches amortize startup. Both screening and repeats report median paired old/new time, with values above 1 favoring the candidate.

- A bitmap preserving the old marking order and iterating remaining bits gave 0.987× at one million. Combining the three most frequent strides into a periodic mask, labeled wheel, gave 1.322×. In [Linux ARM64 GCC trials](p1.log) this version is sieve move. Median time fell from 1519.27 to 686.58 μs with 9/9 wins.
- Fixed object kinds allowed testing stored masks, cached rotations, split arrays and explicit branches. The [second](sh2.log) and [third](sh3.log) GCC experiments found wider records and precomputation sometimes helped at a storage or update cost. The selected exclusive variant retains two u32 fields and achieved 1.053× with 8/10 wins.
- Deferring five-body position updates to a separate pass achieved 1.502× at 20,000 steps with Clang. The [same GCC change](p1.log), nbody move, lost all 9 pairs at 0.874×. Floating-point evaluation and update order stayed unchanged.

## Invariants

Candidate i is `3*i + 1 + (i & 1)`. Advancing 385 32-bit words preserves parity and adds `96*385`, divisible by 5, 7 and 11. Compute at most the first 385 words and replicate them. In the first word remove 1 and restore 5, 7 and 11. Mark multiples of other primes from their squares. Mask the upper tail, locate and clear the lowest set bit repeatedly and feed the checksum in order. `trailing_zeros(u32)` returns 32 for zero.

Each object has one kind. Other candidates in hit are masked to zero and stay zero after shifting or multiplying by x. Pairwise XOR gives the original OR value and combines with the next input's XOR. Every request still reads, dispatches and updates the selected object. Both four- and five-kind versions perform a final traversal.

## Checks

[Independent tests](num-tests.log) compare an integer-by-integer Python sieve at word boundaries, periodic seams, prime squares, random seeds and upper bound overflow. Additional checks cover zero words, low-bit patterns, type and bounds failures. The upstream oracle tested four and five kinds at zero steps, around 1024, random counts and 500,000 steps.

[Retest data](num-replay.json) and [summary](num-replay.log) used one development kit compiling 0.4.1 and candidate sources separately. Each program contained aux and the task. Fresh seeds, eight requests per batch and alternating order followed warm-up. Million-item sieve achieved 1.432× and 500,000-step dispatch 1.120×, both 6/6. Smaller sieves varied, winning only four pairs at 81917. These measure local changes. Whole-program wall time and official results require separate tests.

```sh
make kit
python3 -B tests/num42.py build/goodboy --upstream "$UPSTREAM"
python3 -B tools/num42.py --compiler build/goodboy --previous "$JOBS041" --out /tmp/num42.json
```

UPSTREAM contains engine/oracle.py. JOBS041 is the 0.4.1 fighters/goodboy/jobs directory.
