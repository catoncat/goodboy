# Six-axis candidate projections

Reproduce the [33-language snapshot](field.json) to one decimal, replace TAS v5 with [one v6 PR #44 round](tas6-summary.json), insert one Goodboy version and recompute field means, weights and preferred skins. Project each Goodboy version separately to avoid interaction.

## Inputs

```sh
python3 -B tools/candidate_score.py
python3 -B tools/candidate_score.py paired.json --dev-bytes -1048576 --app-bytes 6144
python3 -B tools/candidate_score.py paired.json --dev-bytes -1048576 --app-bytes 6144 --anchor goodboy.json
```

The first command reports marginal changes. The byte adjustments in the next two commands are examples. The original local calibration requires archived submission JSON outside the public checkout. Use `--anchor` with official CI data for the **baseline** to include measured Docker disk usage. The paired file comes from one `arena.py fight` containing `goodbase-native` and `goodboy-native`. Both byte arguments mean new minus old, defaulting to zero. Development bytes sum installed files. Application bytes measure the released executable.

## Marginal effects

The historical baseline projected Goodboy at 82.163 and TAS v6 at 80.774, a gap of +1.389 and head-to-head score of 52.510. Vary one factor per row and recompute all field weights. A larger gap favors Goodboy.

| Change | Goodboy score delta | Gap delta | Head-to-head delta |
|---|---:|---:|---:|
| Reduce one of source tokens, gzip ratio or change tokens by 10% | +0.1122 | +0.1165 | +0.1436 |
| Cut development time 10% | +0.0301 | +0.0368 | +0.2240 |
| Cut startup time or startup RSS 10% | +0.1069 | +0.1133 | +0.2106 |
| Cut one job time 10% | +0.0121 | +0.0127 | +0.0206 |
| Cut all 20 job times 10% | +0.2354 | +0.2477 | +0.4067 |
| Reduce all extra memory to the 1 MiB floor | +0.0690 | +0.0725 | +0.1166 |
| Add 10 KiB to release | −0.0086 | −0.0092 | −0.0200 |
| Add 1 MiB to development files | −0.0299 | −0.0320 | −0.0694 |
| Halve development files | +0.3830 | +0.4154 | +1.0700 |

Startup memory and extra memory score separately. Per-job extra memory subtracts startup RSS before applying the 1 MiB floor. Its maximum gain here roughly equals six jobs each taking 10% less time. Reducing toolchain size and startup time gave larger opportunities.

## Calibration and sensitivity

- Default source metrics use `submission/goodboy-fight.json`. Peak uses job ratios from `submission/goodboy-tas6-pair.json`, geometrically averaged within each group and scaled by v6 official single-round group values.
- Development, startup and extra memory use [three previous rounds](optimized.json) against v5. Add [local file differences](goodboy-disk.txt) to the official v5 disk measurement. Byte-for-byte transfer to Docker layers is an approximation.
- Measure source directly in a new paired comparison. Aggregate the four runtime axes by round and group and take medians across rounds. Apply component ratios to the old baseline. A source mismatch warns of stale calibration.
- The half-gain scenario takes square roots of favorable runtime ratios. Zero gain sets them to 1. Both preserve regressions, source and disk changes. Gains can already cancel losses within a group. The range of per-round gap changes is descriptive.
- A conservative candidate improves the gap in every round and avoids losing it when runtime gains vanish. A single run warrants replication. The criterion excludes implementation complexity, maintenance and review considerations.

Identical copies of baseline data gave zero change on all axes. Synthetic two-round inputs with all jobs 10% faster and the application 10 KiB larger gave gap changes +0.2397, +0.1172 and −0.0092 across the three scenarios. These test the projection logic only.
