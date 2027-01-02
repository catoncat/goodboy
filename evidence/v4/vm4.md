# Checked VM dispatch and stack experiment

Keep the existing interpreter. It already caches two stack entries and always spills the previous second entry, including padding on a shallow stack. Two plausible changes failed to give a repeatable win on this Apple M4 host.

- **Explicit opcode chain.** Split the shared get/push path into two separate cases so the backend sees one continuous sequence of equality tests. The original Clang release assembly already used a jump table for opcodes starting at set, following a shared get/push path.
- **Conditional spills.** Skip stack stores and refills when the corresponding register holds padding. Valid stacks of depth two or less then avoid spill traffic. The extra branches did not pay for themselves in the standalone comparison.

Both variants assemble the given source, dispatch every instruction and use normal checked memory and stack access. The changes apply equally to the version with rotate. Each passed the existing 240-case differential suite with 22 programs including unrelated forward and backward branches, memory under live values, stack depths through 27 and rotations by large counts.

```sh
python3 -B tools/vm4.py build/goodboy --laps 7
```

Each candidate and the current interpreter were built as separate release executables with a private text-only host kit. After one warm-up, seven alternating paired batches each used six new seeds. All answers agreed. The figures are medians of current divided by candidate child CPU time, including startup and I/O. Higher than one favors the candidate.

| Candidate | Ordinary, 50,000 loops | Wins | Rotate, 37,001 loops | Wins |
| --- | ---: | ---: | ---: | ---: |
| Explicit opcode chain | 0.976× | 1/7 | 0.959× | 2/7 |
| Conditional spills | 0.929× | 2/7 | 0.985× | 1/7 |

An initial multi-variant executable had suggested a 1.054× ordinary speedup for the explicit chain. A different layout gave 0.939× before the independent executable check above. Other exploratory variants included a single cached register, lazy argument loads, interleaved opcodes and operands, a pre-dispatch stack pop, a separate dispatch loop for successive pushes and counting instructions before allocation to give arrays exact bounds. None clearly won in both dialects.

These are local Clang observations. The Linux GCC lowering and official timings remain unverified. A future compiler experiment should inspect whether GCC also forms a jump table and how many bounds checks remain in each dispatch path.
