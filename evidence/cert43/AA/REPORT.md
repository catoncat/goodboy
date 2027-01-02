# Adaptive discovery in 24 probes

On 3,641 internal tasks the initial method uniquely identified 817 and the frozen method 3,288 (90.30%). Single-point exceptions are overrepresented. These results cover only this set. No external tasks or judge feedback informed development.

| Internal tasks | Count | Initial unique | Frozen unique |
|---|---:|---:|---:|
| 0–2 relevant switches, deduplicated under relabeling | 345 | 161 | 345 |
| Three-bit singleton exceptions, exhaustive | 448 | 0 | 446 |
| Four-bit singleton exceptions, exhaustive | 1,120 | 0 | 803 |
| Other generated three-bit cases | 864 | 302 | 863 |
| Other generated four-bit cases | 864 | 354 | 831 |

## Uniqueness

Any function of at most four bits can be extended to a four-bit support. An independent checker projects observations onto 16 cells for each of 70 supports. Conflict eliminates a support. A surviving empty cell admits at least two completions. Once every surviving table is complete, all must agree on every one of 256 inputs. This allows multiple supports to represent the same function. The checker also verifies input type, range, count and uniqueness of probes.

## Revisions

1. The 12 rows from nonzero quadratic residues modulo 11 plus their 12 complements covered all 16 cells on every four-bit projection. Distinct projections can still extrapolate differently. This failed every four-bit single-point exception. The design survives only as an opening and fallback for constant readings.
2. The first eight rows cover all four combinations of every pair. Follow the design through row 17 while a two-switch explanation survives. With one remaining pair, use one of 28 precomputed seven-row endings. Within each pair assignment, swap remaining columns that are identical or complementary on the prefix and correct polarity to preserve coverage. Check whether other four-bit sets can mimic the pair.
3. The general case maintains four-bit candidates as integer bitsets. Probe scores combine expected eliminations, cells filled and budget remaining. Fill gaps directly in a sole surviving table. Singleton and parity hypotheses guide sampling only. Elimination always requires conflicting readings.
4. Scoring only four-bit tables solved 1/32 initial three-bit parity cases. For every assignment of a three-bit model, each of the other five switches needs both 0 and 1. An empty group needs at least two rows and an incomplete nonempty group at least one. Enforcing this constraint and favoring probes that both fill gaps and eliminate alternatives when a single complete three-bit explanation remains gave 144/144 on independently seeded parity cases.

## Replay and limits

Run `nice -n 15 python3 -B verify.py` here with Python 3.10+ for `int.bit_count`. This regenerates `trials.tsv` and aggregate statistics. Seed 829131 samples 144 cases per dimension for each of six classes covering two-point functions, parity, binary and four-valued random tables, count modulo four and selectors. Random cases can repeat or have lower actual dimension. Each row records a decimal mask, table in ascending submask order, two uniqueness verdicts, frozen CPU microseconds, two hex digits per probe and corresponding readings.

Local import CPU was 4.46 ms. Per-task CPU averaged 1.70 ms including local ask checks and excluding the judge. Peak process memory was about 17.7 MiB. Only read-only design and projection data are shared. Observations reset per task.

Late four-bit exceptions remain difficult. An exception first seen at probe 24 on the fixed path can leave 23 compatible four-bit projections. Neither optimality nor universal success follows.
