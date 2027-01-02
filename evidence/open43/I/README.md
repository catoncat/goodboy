# Eight-switch bank I

Using the Python 3.11+ standard library, `author.py` exposes `tasks()` with 96 fixed-order `(family, table)` pairs. Each 256-byte table gives the categorical reading `table[x]`. Bit j denotes switch j, starting with bit 0 at the low end. Each device has its own seed and retries. Families shuffle internally. There is no file input, external state or cross-task dependency.

## Held-out protocol

Only one device interface is visible. Keep the source, family, index, truth table and this guide with the evaluator. Save all 256 predictions after 24, 48 and 96 adaptive probes. Track complete-table and unseen-cell accuracy together with the hypothesis, predicted refutation and observed counterexample. Some switches act only in narrow contexts. Recovery need not be unique. Construction used no solver or score filtering.

## Families

Each family includes six mechanisms with four devices each. Wiring, polarity and symbols vary independently.

- **weir** combines two loads by addition, limiting, heavier-side preference, complementary gain, gated gain or imbalance cost. Thresholds never divide equal energies.
- **spindle** applies enabled switches sequentially to a four-state mechanism. XOR, cyclic shifts, reflection with rotation, swaps and permutations, limited stepping and irreversible merging vary order dependence and reversibility.
- **inlay** conditionally rewrites a base reading with blocks, biased groups, balanced splits, pairs, overlaps or ring adjacency. Some triggers affect only one category, creating rare measurable exceptions.
- **crease** bins violation costs on signed networks. Chains, trees and cyclic networks use free or fixed boundaries, sometimes with extra edges. Free boundaries permit global flip symmetry. Fixed boundaries provide a control.

## Verification

Check the source with `shasum -a 256 -c freeze.sha256`. Recompute the ordered digest on the last line of `validation.txt` below.

```sh
python3 -B - <<'PY'
from author import tasks
from hashlib import sha256
data = tasks()
assert data == tasks()
print(sha256(b''.join(k.encode('ascii') + b'\0' + t for k, t in data)).hexdigest())
PY
```

Any changing edge among 128 per direction establishes relevance. For each direction sort counts of the four same-color and six unequal-color edge types separately. Sort the eight directional records and add sorted frequencies of the four readings. The 96 signatures are distinct and invariant under wiring permutations, polarity changes and output relabeling.
