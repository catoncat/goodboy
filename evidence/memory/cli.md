# Building stream programs with goodboy-memory

Use Python 3.10+ and the local toolchain from the research checkout. Run `make -j1 kit` first. Both commands work offline. Choose a new output path. The directory appears only after compilation and validation.

## Ordered-pair contracts

`build` accepts the ordered event-pair contracts used by `tools/goodboy-future`. This example observes two records and undoes the second. Each line starts independently and produces a final observation.

```sh
work=$(mktemp -d)
tools/goodboy-memory build tests/billing-undo.future "$work/billing"
printf '%s\n' '[{"region":0,"revision":0},{"region":1,"revision":1},"?","undo"]' |
  tools/goodboy-future run "$work/billing"
```

Expected output is `[{"total": 151}, {"total": 0}]`. Undo on an empty history leaves it empty. Declaring `observe total, length` adds length to each observation.

The default `--orders 1` uses natural order. `--orders 5` tries five deterministic elimination orders, minimizing dimension, nonzero count and coefficient bit length in that order. Timing is excluded. Both integer transformations are checked over the full rate matrix. Generated code must pass empty, singleton and all ordered-pair histories, midstream observations and, where supported, undo and replay.

The directory contains the original `source.future`, generated `program.boy`, executable `program` and `state.json`. The plan stores projection, increment and readout matrices plus trial costs. Use `goodboy-future run` to encode JSON input.

## Trusted Python specifications

**Only use trusted files.** The `infer` command executes the Python file and imports locally. This example counts adjacent occurrences of 01.

```sh
cat > "$work/pairs.py" <<'PY'
def make():
    def query(word):
        return sum(a == 0 and b == 1 for a, b in zip(word, word[1:]))
    def step(previous, symbol):
        return symbol, int(previous == 0 and symbol == 1)
    return 2, query, None, step
PY
tools/goodboy-memory infer "$work/pairs.py" "$work/pairs" --method tree --blocks
printf '01011\n\n' | "$work/pairs/program"
```

Expected outputs are 2 and 0. Each line is an independent word over consecutive digits starting at zero. Blank lines are valid. Scores print in decimal with unsigned 32-bit wraparound.

The first four values returned by `make()` are alphabet size k (1–10), whole-word function `query(tuple)`, hashable initial state and independent `step(state, symbol)`. Further values are ignored. The empty word must score zero. Each step returns a hashable successor and an integer increment.

| Method | Representation |
| --- | --- |
| `finite` (default) | Finite control partitioned by future observations |
| `tree` | Branch-specific observations for finite control |
| `runs`, `min-runs` | Max or min delays inferred from short repeated-symbol strings |
| `delay`, `min-delay` | Counterexample-guided max or min delays |
| `upper`, `lower` | Multi-register maximum or minimum of weighted candidates |

Only finite and tree accept `--blocks`. Every block is checked from every state. If no layout works or a shared table fails verification, the tool emits ordinary code and records `blocks.reason` in `state.json`.

Reachable product states are verified against `step`. All words of length 0–4 and selected longer words cross-check query, step and compiled code. Agreement between Python definitions is sampled. The all-length certificate is relative to step. Uncertified or over-budget models are withheld.

Outputs are `program.boy`, `program` and `state.json`. Fields `method`, `fit` and `layout` describe requested search, model/checks/lower bounds and emitted layout. Both commands record SHA-256 digests of input, source, front end and executable. Run `python3 -B tools/remember/cli_smoke.py` for a temporary-directory regression.
