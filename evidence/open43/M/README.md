# Independent stress bank M

Only the current query interface is visible to the solver. The evaluator retains families, order, generator, complete tables and simplified hypotheses. Readings depend only on input. The evaluator enforces 24, 48 and 96 probes.

Use the Python 3.11+ standard library and `author.tasks()` for 96 `(family, table)` pairs, 24 per family. Input `0 <= x <= 255` yields `table[x]`. Switch j uses mask `1 << j`. Fixed digest order chooses parameters, wiring, polarity and labels. Rules generate readings without external data, global random state or cross-task learning.

## Construction

Each device has an independently computable simplified hypothesis. Its `read` returns simplified and complete readings, but the public interface exposes only complete readings. The simplified model measures support for a false law and need not be the best fit.

- **A** shifts readings under shared XOR checks with separate pivot bits. A second conditional check pattern can trigger a shift on some devices. Ignoring joint checks can fail at widely separated inputs.
- **B** quantizes a weighted difference by bins, magnitude or remainder. Overload causes a slip. Equal differences can have different total loads. Thresholds preserve ties.
- **C** uses two supplies controlling indicator bits. A tie line combines series, parallel or majority elements. Independent supply fails only when initial states differ and the tie conducts.
- **D** counts neighboring changes, adjacent one pairs, isolated bits or weighted activity on a ring. Directional pattern matches can wrap and repeat. Rotation symmetry survives while reflection may fail.

## Checks

Run with assertions enabled.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -ISB author.py | diff -u validation.txt -
```

Exhaustive checks establish dependence whenever toggling switch j changes a reading. `n3` through `n8` count devices by active dimension. Sorted reading frequencies and sorted counts of inputs changed by each switch are invariant under switch permutations, polarity changes and output renaming. All 96 signatures differ.

`D` counts disagreements between complete and simplified models over 256 inputs. In 34 devices the simplification covers at least 240 inputs. All exceptions follow rules. These counts measure counterexample density only. The final digest concatenates each one-byte ASCII family name and the 256-byte table in order.
