# Evaluation fixed before opening the test sets

Starting from a verified planning problem, the experiment tests whether deletion, re-solving and counterexamples can uncover changes that preserve the complete answer. These changes challenge earlier experience and supply new memory in a format the original Goodboy program can consume. Only the available action set and external deadline may change. Author-visible parameters, states and rules remain fixed.

## Discovery and verification

The native program generates 1,571 training pairs from 80 earlier tables and selects program 287 from 512 candidates. Another 240 earlier tables are reserved for checking the induced rule. Subsequent work uses only the original 553 practice inputs. Record both exhaustive re-solving and joint verification after predicting a change.

The minimum worst-case number of questions must agree between an original and its rewrite. So must the complete visible actions and replies for every initial world. Record refusals due to lack of a guarantee separately. An unresolved case cannot establish equivalence. The 106 earlier final tasks are known and cannot count as new data.

## Selection and controls

The predetermined main comparison is `parent`, the original card 93, against the reconstructed `rebuild` card. Keep the same five features, two-level tree, 25 methods with effort counts and public controller. The new learner greedily fits the root and then the children. It minimizes the sum across groups of the maximum excess cost of any representation over the best method for that representation.

For earlier tasks without a guarantee, use only the original row to avoid overrepresenting trivial refusals. Otherwise take the original row, the closest method-switch point and the tightest endpoint, removing duplicates. This gives 961 rows in 553 groups. Disabling the new evidence must reproduce the original card.

Compare against training with the action count masked, treating the same 961 rows independently, adding only the 56 changes that switch methods, repeating the 56 corresponding original tasks, the original course's best fixed method 15, methods 0 and 21 and the original version 20.

Use the prior cost convention. Add per-state checks, actual `step` calls, node expansions, sorting participation, cache hits and graph seed checks. Graph scans and expansions are already included. If a candidate exceeds its limit, retry with the original and accumulate both costs. Stop ranking if the reference also exceeds the limit. A missing answer cannot count as savings.

## Endpoints

Report `blind1`, `blind2` and `blind3` from three independent authors separately. Parameter variants of one mechanism form one family. The primary test requires reductions in both total estimated cost and per-state checks on unchanged new inputs. Also report expansions, actual `step` calls and the distribution of gains and losses. Limit any conclusions if one family accounts for all gains or a fixed or simpler control performs better. Operation counts do not measure elapsed time. Contributors may know the earlier project context.

For solvable new tasks, the secondary test asks whether any verified rewrite still forces a method switch. Compare the larger excess cost of the original and tightest endpoint. Include only transformations with proven identical answers. Separately report rewrites found by targeting the original card. Selection biases those cases against that card, so they cannot decide the main result. Predicted changes are hypotheses only. Re-solve every endpoint used for training or scoring independently. Keep the primary method and metrics fixed after opening the test sets.
