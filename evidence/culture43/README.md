# Transferring search behavior between generations

Does partial observation of an earlier learner convey a reusable way to measure a new instrument? After 16 generations, six fragments produced five additional correct answers and 12 fewer errors than a fresh start. Complete observation helped much more. Masking the readings in the fragments also outperformed the unmasked fragments. No stable compositional language emerged in this experiment.

The design draws on experiments in [iterated learning](https://www.pure.ed.ac.uk/ws/portalfiles/portal/8776820/cumulative_cultural.pdf#page=2) and the interaction between [compression and communication](https://dspace.stir.ac.uk/bitstream/1893/22564/1/Kirby%20et%20al_Cognition_2015.pdf#page=1).

## Partial observation

Each device maps eight binary switches to readings in 0..3. The [learner](../../tests/culture43/behavior.boy) measures 24 settings and fits a complete table using at most four switches. The independent judge compares the prediction on all 256 settings. A correct prediction can still be underdetermined by the observations, as the [identifiability study](../cert43/README.md) shows.

Six chains start from generation zero. Each generation tests eight candidates on the same eight fresh three-switch devices. Selection favors exact tables, then fewer errors, then coverage of four-switch projections. Python constructs and ranks candidates. Fresh Goodboy processes query and infer responses.

An [observer](../../tests/culture43/behavior.py) selects six nonadjacent transitions from the winner's first device and shuffles them. Each shows the initial setting and reading, which switches changed and the new reading. The [receiver](../../tests/culture43/reconstruct.py) can recover at most 12 settings. It receives no timing, program, score or hidden state. It reorders, samples and fills in settings with fresh randomness. The preference for a changed reading is built into the reconstruction method. Processes share a host and use a fixed input protocol.

[Protocol](behavior.md) · [Transmissions](behavior-run/transmission.jsonl)

The test set contains 144 devices held out from transmission. There are 48 three-switch tables and 24 each for two switches, conditional selection, counting and five switches. The last class exceeds the learner's representation. The six starts give 864 paired trials on the same devices.

| Observation | Gen 0 | Gen 1 | Gen 4 | Gen 8 | Gen 16 | Final wrong / abstained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fresh start | 343 | 358 | 397 | 400 | 376 | 20 / 468 |
| Six fragments | 343 | 385 | 348 | 384 | 381 | 8 / 475 |
| Complete behavior | 343 | 370 | 394 | 397 | 429 | 8 / 427 |
| Mismatched contexts and outcomes | 343 | 372 | 398 | 371 | 362 | 10 / 492 |
| Fragments without readings | 343 | 392 | 399 | 371 | 399 | 11 / 454 |
| Fragments without score-based selection | 343 | 351 | 361 | 356 | 374 | 4 / 486 |

The six gains from fragments were −18, 6, 15, 5, −13 and 10. The differences across starts exceed the combined gain. Training took about 15.2 CPU seconds and the full run about 16 seconds. [Scores](behavior-run/summary.csv) · [4,896 proposals](behavior-run/training.csv) · [25,920 outcomes](behavior-run/outcomes.csv) · [Timing](behavior-run/time.log)

All six intact final transitions reproduced the original results. Rotating consequences among the fragments reduced the total from 381 to 371. Of 36 single-fragment deletions, 20 helped, 15 hurt and one tied. On chain zero, dropping fragment six raised the score from 56 to 69, gaining 15 and losing two. Deletion also changes subsequent sampling. No concrete switch flip persisted through all 17 generations of any chain. [Interventions](behavior-run/causal.csv) · [Audit](../../tests/culture43/audit.py)

## Direct transmission of a program

Two earlier experiments passed cyclic switch-flip programs of 1–16 bytes. Each generation restarted without device data. These studies used different test sets from the partial-observation study.

In the [first design](plan.md), each of six chains tested eight proposals on 12 new devices per generation, giving 1,152 training environments. Correct answers went from 327 to 388, 430, 405 and 402 at generations 1, 4, 8 and 16. Equal-budget random screening scored 394, repeated reset 375 and shuffling 374. Selection by length alone collapsed to a single byte and failed all 864 trials. Adding feedback increased the score from 328 to 426, but disabling feedback in that implementation reached 433. [Revision](decision.md) · [Learner](../../tests/culture43/learner.boy) · [Driver](../../tests/culture43/run.py) · [Scores](scores.csv) · [Lineage](pedigree.csv) · [Programs](snapshots.json)

The [second design](transfer.md) measured coverage of switch subsets before consulting a device. A paired edit changes adjacent instructions so the second compensates for the first. The three search methods tested 128 proposals for each start, 2,304 proposals in about 0.27 CPU seconds. The coverage objective and edit operator were supplied by the implementation.

| Strategy | Correct | Incorrect |
| --- | ---: | ---: |
| Ancestor | 337 | 109 |
| Prior experiment's winner | 391 | 63 |
| One generation of random selection | 470 | 67 |
| Iterated transmission | 493 | 41 |
| Iterated transmission with paired edits | 591 | 70 |

The last row gained correct answers and increased errors. It solved none of the five-switch devices. [Implementation](../../tests/culture43/geometry.py) · [Evolution](geometry/evolution.csv) · [Scores](geometry/scores.csv) · [Individual cases](geometry/detail.csv)

## Reproduce

With Python 3.11+ and a C11 compiler, run `nice -n 15 sh tests/culture43/replay.sh "$(mktemp -d)/culture"`. The script compares non-timing results and verifies 612 transmissions, all test sets and 48 interventions. [Recorded verification](replay.log)
