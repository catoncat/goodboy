# Transmitting a way to ask questions

An instrument has eight binary switches and four possible readings. The relevant switches are initially unknown. After at most 24 probes, the learner must infer an exact program from the readings. The evaluator verifies all 256 settings. Deduplicate evaluation and training worlds by their complete response vectors. Evaluation tasks remain unavailable during transmission.

Each generation starts in a new process. Its only inherited message is a cyclic action sequence. Each byte specifies which switches to flip together, starting with every switch off. The bytes contain no readings, solutions, world identities or task IDs. The experiment supplies the action language, mutations, selection rule and decoder's hypothesis family. The program can change the switch groups, their order and the period.

The initial decoder searches in order of increasing input count, up to four switches. A rule must explain every observation and have an observation for every local input combination. The question is whether a discovery method can be transmitted without any task-specific solution.

Development seeds permit revisions after failures. Freeze the final experiment before the first generation. Use six chains of 16 generations, with eight candidate messages per generation and 12 new environments per candidate. Match initial conditions, generations, test tasks and per-generation budgets across length-only selection, joint selection for discrimination and brevity, and fresh generation each round. Compare against the best program from a single generation with the same total proposal count to separate cumulative change from one-shot random search. Additional controls shuffle the message, remove one instruction or use the ancestor.

Record early, middle and final messages and how many correct programs the same learner independently recovers on unfamiliar environments. Report successes and costs separately, including negative transfer. Train on random three-switch tables and hold out both similar and structurally different tasks. Success within one family cannot establish spontaneous discovery of a general method.
