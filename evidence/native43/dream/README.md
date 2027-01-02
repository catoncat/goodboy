# Synthetic practice and learned search policies

Run `sh tests/native43/dream.sh GROWTH_DIR "$(mktemp -d)" build/goodboy` from the project root. Paths below refer to the output directory. The archive retains policy, training stream, libraries, summaries and compilation index `verified.csv`. Per-task inputs and binaries are regenerated.

Both branches start from the growth library after task 100. Replay copies tasks 1–64. Dream generates independent exercises from that same original snapshot with seed 71291 plus index. Induction sees 12 rows. Only programs passing all 128 independent checks enter the branch's library. In `stream`, each successful synthetic prefix precedes its 12 examples. Check with `goodboy dream < stream | cmp - policy`.

In `train.csv` and `exam.csv`, snapshot counts all preceding exercises including failures. A pass covers all 128 rows. Wrong results end with first failing row, x, y, prediction and truth. None indicates no prefix. Search CPU is in µs. Each test in 101–116 and 201–212 uses seed 849221 plus ID with five independent read-only calls to `grow`. Awake uses the original library, extra raises `GOODBOY_BUDGET` to 48000, replay uses the replay library, dream uses the synthetic library and method adds `GOODBOY_POLICY` pointing to `policy` on top of dream. Other configurations clear both overrides.

The `cases/replay`, `cases/dream` and `cases/exam` directories contain task tables, samples, inputs and expected outputs. Rejudge with `bin/judge "$prefix" < cases/exam/ID.txt`. Sources follow `source/phase/snapshot-mode-ID.boy`. Every successful test also runs. The compilation index in `verified/index.csv` tracks reuse of byte-identical sources. Compare with `cmp cases/exam/ID.expected verified/snapshot-mode-ID.actual`.
