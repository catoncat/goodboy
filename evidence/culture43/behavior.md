# Learning from incomplete behavior

Each generation tackles a new instrument identification problem. An action flips a subset of switches. From the winner's 24 actual measurements, the evaluator takes six nonadjacent transitions and shuffles them. Each fragment contains only the prior setting and reading, the switches flipped and the resulting reading. The other 12 positions, timing, program, internal state, scores, identity and any purpose-built message are withheld.

Each generation runs in a fresh process with only the fragments and fresh randomness. The recipient reconstructs possible experiments, tries them independently and passes on observations of the selected behavior. A fixed reconstruction algorithm interprets fragments for continuity, favors transitions that distinguish readings, fills in missing settings and introduces perturbations.

## Protocol

Use six initial conditions and 16 generations. Each generation tests eight candidates on the same eight new three-switch devices, with 24 measurements per candidate per device. Rank by full-domain successes, then fewer wrong answers, then the number of four-switch projections covered. Only six fragments from the first device reach the next generation.

The four main conditions are no fragments, complete trajectory, partial trajectory and partial trajectory with action/context pairings shuffled. Additional controls remove readings or use a copying preference alone. Every condition has the same number of candidates and measurements. The frozen script specifies seeds and algorithms.

Evaluate all conditions on the same 144 devices excluded from transmission. Deduplicate against training and previous holdouts and verify all 256 settings. Evaluation never updates the learner. Report generations 0, 1, 4, 8 and 16. The primary comparison is generation 16 against its contemporaneous controls, independent of earlier peaks. Measure effects of shuffling, suppressing readings and shortening transmission. Evidence for an emergent language would require reusable behavior whose combinations reliably distinguish functions.
