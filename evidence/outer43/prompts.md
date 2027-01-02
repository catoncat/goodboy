# Transfer across unfamiliar systems

The experiment asks whether a fixed learner can propose, test and discard assumptions about a new system. The evaluator provides observations through a query interface. It supplies no domain-specific solver. Each learner runs offline. A control removes the learned information to isolate the effect on search.

The four candidate implementations P, Q, R and T share the same interface. Their development sets and test generators were separate. Each had a single-thread budget of roughly 40 CPU seconds, 120 MB of memory and 8 MB of disk. The evaluation records a source digest for each implementation.

## Finding routes

Each of S and U defines three deterministic systems. A state is a tuple of six integers in 0..6. Each of five actions maps any valid state to another valid state. The interface is `step(world, state, a) -> tuple`, with world IDs 0, 1 and 2.

The learner can issue 256 exploratory queries per system, then 384 per routing problem. Targets are produced by applying five to ten random actions to a random start state. A successful route contains at most 16 actions. The generators vary the mathematical structure, avoid large numbers of trivial short routes and include rules that can falsify simple assumptions. The additional set V emphasizes local and irreversible effects.

## Predicting transitions

Generator W supplies three systems with 16–90 readings and 6–10 buttons. Each table returned by `world(i)` is indexed by button and then by reading. Every transition is deterministic and all readings are reachable from the first. The evaluator independently permutes the reading and button labels. The learner sees unordered symbols, can probe about 20–30% of the transitions and predicts the rest.

## Independent repeat

Z supplies three additional systems for each protocol. The route test uses 24 problems per system. All generators are self-contained Python standard-library modules, and validation records accompany the source digests. Generator budgets ranged from 10 to 15 CPU seconds, 80 to 100 MB of memory and 3 to 5 MB of disk.
