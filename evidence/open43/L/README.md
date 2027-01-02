# Eight-switch bank L

The evaluator retains code, indices, family names, documentation and complete tables. Each device starts fresh with only the public measurement rules and selected readings exposed. The same fixed table serves 24, 48 and 96 probes. Finite observations may leave unseen readings ambiguous, with no guarantee of full recovery at any budget.

## Interface

Under the Python 3.11+ standard library, `author.tasks()` returns a fresh fixed-order `list[tuple[str, bytes]]` of family names and tables. Input x gives `table[x]`. Bits 0 and 7 are the least and most significant switches. Independent fixed seeds require no other tasks, files, clock, process hashes or global random state.

Run here. The second command should reproduce `validation.txt`.

```sh
shasum -a 256 -c freeze.sha256
python3 -I -B -S author.py
```

## Families

Each family includes six mechanisms with four devices each. Local mechanisms precede independent wiring, polarity and label choices. Randomness selects fixed parameters only. Measurements are noiseless.

- A measures total violation cost for coupled elements with preferred relative states. Topology, boundaries and sensing determine local flip effects.
- B routes a signal through bypassable four-port elements. Some commute, some redirect later paths and some merge paths.
- C compares four channels using bias, tolerances, two-region bottlenecks or joint compensation. A fixed internal order resolves ties.
- D combines a background law with local interactions, selectable branches and rare exceptions. Apparent regularities can be conditional.

Some simple hypotheses hold while others fail under one targeted intervention. Rare exceptions test overconfidence. No solver calibrated difficulty.

## Checks

For each switch, one unequal pair among its 128 edges establishes dependence. In addition to bytewise deduplication, count unordered input pairs with differing readings under each one-bit and two-bit flip. Sort both count lists separately and add the sorted four output frequencies. The resulting signatures are unchanged by switch permutations, polarity reversals and output relabeling. All 96 differ, excluding duplicates under these operations.

The ordered dataset digest hashes the concatenation of the ASCII family name, a zero byte and 256 reading bytes for each device. `freeze.sha256` covers the source separately.
