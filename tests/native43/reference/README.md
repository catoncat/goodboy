# DreamCoder recognition baseline

This optional control measures how a recognition network ranks expression primitives from 12 integer examples for a shared searcher. Goodboy builds, runs and learns without these dependencies. The experiment excludes full DreamCoder search, library learning and repeated wake/sleep cycles.

## Environment and inference

The setup script targets macOS arm64 with uv, Python 3.11.14, curl and shasum. It requires network access during setup. Single-thread CPU inference works offline. The isolated environment used about 364 MiB. Other platforms have different wheel sizes and dependencies.

The public repository omits `model.pt`. For a byte-identical replay supply the original local file matching the recorded checksum. For a fresh comparison use the retraining command below after setup and replace the inference path with `"$D/model.pt"`. A new training run may differ from the archived one.

```sh
R=tests/native43/reference
E=evidence/native43/reference
D=$(mktemp -d)
nice -n 15 sh "$R/setup.sh" "$D"
(cd "$E" && shasum -a 256 -c checksums.sha256)
unset PYTHONPATH
export PYTHONHASHSEED=0 PYTHONNOUSERSITE=1 TMPDIR="$D/tmp"
nice -n 15 "$D/venv/bin/python" -B "$R/dream.py" rank "$E/model.pt" --leaves \
    < samples.txt > "$D/logp.txt" 2> "$D/time.log"
```

Supply decimal `x y f` triples separated by spaces, 12 rows per task. Blank lines are ignored and incomplete final tasks fail. Each output line contains natural log probabilities in order `* + - m n a x y 0 1` for multiply, add, subtract, maximum, minimum, absolute value and leaves. Exponentiating and summing all ten gives 1. Omitting `--leaves` retains the first six with their original probability mass. Higher values rank earlier. Equal variable types split probability evenly.

In `time.log`, `load_s` includes imports through loading weights. `predict_s` includes Task creation, features, grammar generation, normalization and numeric checks, excluding stdin waits and output. `total_s` includes I/O but excludes interpreter startup. Streaming tasks amortizes loading. Keep these separate from whole-task timings including compile, search and process launch.

## Retraining

```sh
nice -n 15 "$D/venv/bin/python" -B "$R/dream.py" train "$D/model.pt" 314159 3072 \
    2> "$D/train.log"
```

The reference state dictionary has 16,113 parameters. The archive retains the training log and digest. No upstream weights for this integer grammar were available. Python, NumPy and PyTorch use fixed seeds, though floating-point results can vary by platform.

1. Draw `int -> int -> int` programs from a uniform grammar with six operations, 0, 1 and two bound integer variables. Choose depth 2–5 uniformly and an independent bound from 3, 9, 31 and 99. Sample 12 input pairs uniformly in the symmetric inclusive range. Reject constant outputs. Training has no evaluation inputs, names or answers.
2. Each program yields a single-solution Frontier. Use 1,024 tasks with the upstream noncontextual model, bidirectional GRU (32 per direction), mean pooling, a 64-unit tanh layer and grammar output. Encode integers as decimal symbols with optional sign. `RecognitionModel.train` uses vectorized Frontier KL, learning rate 0.001, one CPU thread and zero online Helmholtz fraction. The upstream strict step cutoff of 3,071 gives 3,072 updates.
3. `grammarOfTask` yields a grammar and `Grammar.buildCandidates` normalizes it in the two-variable context. The adapter only reorders probabilities. Training executes Python integers. Distribution shift, synthetic task count and model size affect results.

## Source and scope

The experiment pins [ellisk42/ec at cb0e63f5](https://github.com/ellisk42/ec/tree/cb0e63f5c33cd2de360b791038b0f5272750270e), using the original [recognition loop](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/recognition.py), [grammar code](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/grammar.py) and [Frontier](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/frontier.py). Setup downloads 11 files and checks `upstream.sha256`. Namespace package loading bypasses historical pickle imports in upstream `__init__.py` without patching modules. PyTorch 2.2.2 and NumPy 1.26.4 differ from the paper-era environment.

The comparison evaluates this specific trained recognizer with the shared searcher. It cannot establish the performance of the entire system. Remove the temporary environment after saving required logs.
