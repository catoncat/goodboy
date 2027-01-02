# Generating a second kind of hypothesis

The first version retained frequent global switch-flip patterns and accepted a new generator only if all compositions with accepted changes remained consistent. It failed on both weighted readings and thresholds. Flipping two switches together may preserve the reading only if their original values differ.

The revision proposes substitutions of local settings. When two observations have equal readings, discard unchanged switches and retain the two remaining local patterns as candidates for mutual substitution. Only after observing support in another context does it try applying the rule in every context. If any two real readings conflict in the resulting reachable equivalence classes, withdraw the entire substitution. New evidence can directly refute an older rule. The learner receives no sum or threshold formula.

With the measurement method fixed, adding the new hypothesis generator raised complete recovery after 96 measurements from 48/88 to 64/88 on development cases. Actively pursuing only the strongest disagreements reduced that to 58. Before opening independent tasks and outside approaches, select `mixed` with the first version's question selection. Compare removing either hypothesis family, fixing the measurement schedule and prioritizing disagreements.

The revised acceptance rule requires the same complete table to survive three consecutive checks four steps apart, for at least 12 steps. A direct counterexample between checks resets the count. This is provisional trust and cannot rule out rare exceptions. Evaluate the first and second measurement sets separately without counting the same development data twice as held-out evidence.
