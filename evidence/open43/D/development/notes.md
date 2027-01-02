# Revision history

- `initial.py` completed minimum consistent projections. On 32 devices at seed 11 it got 5, 7 and 10 exact tables and net −31, −13 and −2. A unique complete projection can still merge rare exceptions.
- v1 added alternative partitions, bit planes, algebraic elimination and competing probes. Seeds 11 and 12 with 64 devices gave 23, 38 and 48. v2 changed openings and acceptance, producing 20, 38 and 48 with an early regression.
- v3 added two-table decomposition, comparisons, cyclic steps and reselection at 20. Seeds 11–13 with 96 devices gave 38, 66 and 81. Reinstating only the original 16-point array in `oa.py` yielded 39, 68 and 82, so that array was retained.
- Multiplexers, priority branches and minority colors were sometimes accepted after intermediate errors. Final changes added monochrome face peeling, minority affine closure, multiple boundary probes and stricter acceptance after refutation. The same 96 devices gave 39, 71 and 84 with scores 27, 51 and 75. See `v4.txt` and `fail4.tsv`. Earlier files match version numbers. Only summary data remains for oa. Sample sizes varied, so compare matched seeds only.
