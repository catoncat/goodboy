# Independent practice course

Run `python3 -B make.py` in this directory to generate 100 ASCII lines. Each task contains only the state count, button count, complete transition table for each button and a target vector. The offline generator omits the original button sequence, domain names, scores and answers. Two runs produced byte-identical output before the course was frozen.

| Family | System | Effect of one action | Vectors discovered |
|---|---|---|---:|
| 0 | Shift calendar | Move the date, jump to handover or return to the start of the shift | 50–853 |
| 1 | Twin reservoirs | Fill, drain, transfer or adjust both levels | 52–1,766 |
| 2 | Stage positions | Cycle several performers or swap pairs of roles | 54–829 |
| 3 | Narrow sign | Insert a column, reverse the display order or toggle selected columns | 55–1,179 |
| 4 | Workstations | Each station interprets a common command as wait, advance, rework or divert | 85–1,883 |

Each family contributes 20 tasks, interleaved anonymously over 20 rounds. With zero-based round and position indices, task j of round i belongs to family (i+j) mod 5. Every prefix of length divisible by 5 contains equal numbers from each family. Each task renames the states and shuffles the buttons. A random sequence of 5 to 9 actions generates the target mapping. The generator then relaxes some endpoint constraints. In 65 tasks at least one endpoint is unspecified. The generator uses a fixed Python standard library random sequence. Check the output digest when reproducing it.

Task generation used the interface specification alone, independently of the learner, earlier courses and other generators. A separate breadth-first traversal counted vectors from the identity through the first match, inclusive. The course takes the first 20 cases per family with 50 to 2,000 discoveries. The generator stores the selected indices and contains no solver. For each line, `reference` and `replay` in the shared `judge.py` found a shortest word and checked the specified positions. All 100 tasks were solvable and replayed successfully. Shortest lengths ranged from 3 to 7. All input lines were distinct.

This size-controlled course contains 100 solvable samples from five mathematical families. The separation of task authorship and solver implementation was procedural. The design shared project context, had no operating-system isolation and provides only internal validation.
