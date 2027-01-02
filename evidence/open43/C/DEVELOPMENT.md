# Development measurements

Low-priority serial runs use `check.py` to generate seeded truths. Callbacks transmit readings only. Logs give family, count, three groups of exact tables, unseen accuracy percentage, net score and false acceptances, then mean milliseconds including callback checks. Different seeds can repeat fixed rules.

1. `initial.py`, seed 0, `initial.log`. Pick the smallest consistent projection and accept when full. Final 11/24 with 6 false acceptances and 60.30 ms. XOR fell back to large projections. Missing rare values produced overconfidence.
2. `design.py` searched openings by input coverage alone. Conflict bitsets, branch and algebra candidates and whole-table stability were added. `round1.log` uses seeds 0–1. The 288 comparison devices from seeds 10–21 gave 132/193/232 in `ablation.log`. Long condition chains and adjacent-pair counts failed entirely at 96.
3. `round2.log` uses the same 288. Intervene near rare readings and probe small leaves and ordered split boundaries. Add translation subgroups and local counts. Exact counts became 133/224/265. Both previously missed classes reached 12/12. Three false projections were still accepted at 24.
4. `round3.log` tightens early acceptance, adds extreme probes and disagreements and limits competition between neighborhood probes and projection coverage. Counts were 135/225/268 with 1/1/0 false acceptances. Early four-bit rare-event hits fell from 7 to 2. The final variant restored rare-neighbor probes for two-color projections. Grouped changes prevent individual attribution.
5. Validate on seeds 1000–1019 and separately perturb one point. Run in the output directory.

```sh
nice -n 15 python3 -B check.py initial 1 0
nice -n 15 python3 -B check.py policy 20 1000
nice -n 15 python3 -B stress.py policy
shasum -a 256 -c freeze.sha256
```
