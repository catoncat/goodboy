# Instrument identification without a sparsity bound

The learner knows only that eight binary switches yield a noiseless reading of 0, 1, 2 or 3. Any deterministic function is legal. There is no hidden cap on the number of relevant switches. Start from scratch for each instrument. After 24, 48 and 96 distinct measurements in one sequence, submit a complete table consistent with the readings, a provisional acceptance flag and a short explanation. The learner receives only the readings it requests, without scores or counterexamples. While even one input is unobserved, changing its value produces another compatible world. None of the three checkpoints admits an unconditional proof of uniqueness.

## Evaluation

G and H each supply 96 instruments for the primary test. Keep the original order. Report identical complete functions across sets and matches to the main development data. At every checkpoint record exact tables among all predictions, accuracy on unmeasured inputs, correct and incorrect provisional acceptances, cost and the first actual observation refuting the previous prediction. A correct acceptance earns 1, an acceptance with even one error costs 4 and abstention scores 0. Exact table recovery remains the objective. The score measures the value of accepting a table.

Report all methods in each round without retrospective combinations. Use new independent authors for checks after a revision. Development and test design were separated by workspace and project role on a shared machine, without operating-system isolation.

## Evaluator and controls

A through F developed independent methods. The seventh is written in Goodboy. For every proposal, the evaluator reconstructs the observed set and checks all 256 settings independently. It also finds the minimum number of relevant switches forced by the observations. A candidate subset is impossible if two different readings have the same projection. Otherwise the partial table can always be completed consistently. This minimum is a logical lower bound and cannot establish that all remaining switches are irrelevant.

Controls include the previously frozen four-switch program, nearest-neighbor completion and a projection method with no limit on the number of relevant inputs. The earlier program may stop early. Record its original table, abstention or contradiction result. Enforce the observation budget and time question selection and reconstruction separately. Test whether a frozen program withdraws a hypothesis when an exception indistinguishable from earlier observations appears. Count extra measurements for exhaustive verification separately. This experiment has no compiler-speed or benchmark-ranking objective.

The initial choice was `translate.boy`, fixed before the other methods and tasks were available. Ablations disable active point selection or allow flipping only a single irrelevant switch. Additional development controls use nearest neighbors and the smallest consistent switch subset without a size cap. The first acceptance rule requires complete coverage for at least nine steps and does not require the prediction to stay identical throughout. Report later tests separately. Prioritize exact tables after 96 probes, then unmeasured accuracy, false acceptances and cost. Preserve both earlier checkpoints too.
