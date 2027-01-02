# Experiment sequence

- `initial.py` greedily removed switches and filled holes by nearest neighbor. On two seed sets in `first.log`, 96 probes gave 31% exact. XOR and periodic cases failed.
- v1 added partitions, segments and quadratic elimination. The same seeds reached 78% at 96, missing both multiplexers. At 24 every perturbed linear table was accepted.
- v2 grew translation groups from conflicts, split output bits for trees and added sparse terms and monochrome regions. Three seed sets reached 90% at 96. Mean utility at 24 remained −0.14.
- v3 transposed count groups, introduced patches, boundary probes and refusal conditions. Five seed sets averaged 8.52 ms CPU. The new combination set in `new.log` gave only 28% unseen accuracy for split at 96.
- v4 searched partitions independently for each output coordinate and added sparse cubics. Over the same three combination sets exactness at 96 rose from 59% to 92%. v5 passed uncovered groups back to the probe policy and limited expensive search. Exactness reached 95% but false acceptances remained at 48.
- After freezing, seeds 301–306 supplied `base.log` and `final.log`, recording per-device error counts, acceptance and CPU microseconds. Other logs give exact rate, unseen accuracy, mean score and acceptance rate per stage, each multiplied by 100 and converted to an integer. Compare matched samples only. See `bench.py` and `hard.py`.
