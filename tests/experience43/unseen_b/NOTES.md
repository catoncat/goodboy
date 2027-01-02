# Two broadcast control systems

Run `python3 -B make.py` in this directory for 32 ASCII lines, one task per line. The button order, target format and wildcard follow `tools/experience43/INTERFACE.md`. Line numbers start at 1. Both settings are synthetic discrete models designed independently for this evaluation.

## Lines 1 through 16 · Overlapping carousels

A sample distributor has 8 to 12 positions on a ring. Four or five local carousels each control 4 to 6 consecutive positions. Neighboring segments may overlap. Each action turns one carousel by one position in its fixed direction, cycling all samples in its segment. Initially each position contains one sample. A single button sequence must take each specified sample to its destination. Every transformation is invertible, but an inverse button may be unavailable.

## Lines 17 through 32 · Shuttle without position feedback

A rectangular warehouse contains fixed obstacles. One shuttle starts in an unknown cell. The controller broadcasts one step east, north, west or south. A blocked move leaves the shuttle in place. A single broadcast sequence must reach the specified endpoints for the possible starts. These are mutually exclusive starts of one shuttle, so there are no collisions. A move can merge two possible positions. Once merged, the same subsequent commands can never separate them.

## Generation and independent checks

The generator creates a device and an executable work order for each task. Applying the order to the entire domain supplies the target mapping. For zero-based indices congruent to 1 modulo 3 within a group, it drops one quarter of the endpoint constraints, rounded down. It permutes state names and button order independently. The solver receives only the transition table and targets. The work order does not establish optimality.

The initial orders had 5 to 8 steps. Some exceeded the intended search size. The revision adjusted length only by device size, using 5 to 7 steps for four-button carousels, 5 to 6 for five-button carousels and 6 to 7 for shuttles. It retained the seeds and used no learner memories, solver internals or comparison scores. The unusually easy ninth task, with 21 discovered states, remains in the set.

An independent queue search represented complete mappings as tuples. The shared `reference` and `replay` checks agreed on every lexicographically first shortest word and all required endpoints. Carousel lengths ranged from 3 to 7 with 21 to 9,142 states discovered. Shuttle lengths ranged from 4 to 7 with 158 to 12,919 states. Counts include the initial mapping and the first matching target. All instances are solvable. The set cannot assess infeasibility detection or establish transfer to stochastic systems or tasks requiring observations. Both families use finite deterministic transformations.
