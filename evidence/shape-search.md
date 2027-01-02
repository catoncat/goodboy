# Encoding object behavior in seven bytes

The [searcher](../tools/search_shapes.py) separates state update and return value for four object methods. Candidates permute rotate, XOR, addition and multiplication. Each behavior can choose 192 parameter sets including identity. Compare state and output on five inputs, eliminate identities and require matching expression trees for both operations. Of 24 permutations, 6 expressed all four behaviors. Byte and 32-bit layouts yielded 12 measured programs. Each still creates and updates 1024 objects through method calls and performs the complete state fold.

Interleaved M4 runs at 66049, 147011 and 229997 steps outside benchmark sizes selected a byte layout in order XOR, multiply, rotate and add. Each type uses 7 control bytes in addition to an object's method pointer and mutable state. Symbolic checking covered the original four methods. A fifth variant was generated and checked separately.

| Measurement | Original | Synthesized |
|---|---:|---:|
| macOS 500,000 steps, median repeated in-process requests | 3.095 ms | 2.733 ms |
| Linux ARM64 500,000 steps, four short official-timer rounds | 3.060 ms | 2.944 ms |
| Project tokens | 6266 | 6327 |
| Shapes change tokens | 51 | 38 |

Linux used complete programs, the original timer and 24 official inputs with alternating order and at least 0.12 seconds per round. Four rounds cannot establish a small lead. Even full transfer of a 3.8% single-task saving would lower the 20-task geometric mean by about 0.19%. The full entry kept the original. See [training and holdouts](shapes-m4.json) and [interleaved Linux results](shapes-linux.json).

```sh
make kit
python3 tools/search_shapes.py --out build/shapes-experiment
```

A new search can select a different equivalent permutation. It writes only to the designated experiment directory, leaving the entry unchanged.
