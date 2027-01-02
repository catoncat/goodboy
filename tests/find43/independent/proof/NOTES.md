# Checking and emitting Goodboy candidates

Include `gp_check.h` after `history.h` and `contract.h` in `checked.h`. Call `gp_validate` with the actual argument count. Call the other three functions on the same candidate only after validation succeeds. The enclosing compiler supplies range guards, checks for source traps and verifies equivalence across the domain.

`gp_cost` counts nodes reachable from the final node, including parameters and literals. Shared nodes count once. Unused nodes must still be legal but carry no cost and produce no code. Every operation in a valid candidate is pure and safe to evaluate sequentially.

Run `sh replay.sh [snapshot-directory]`. C emitted by the snapshot front end `gen` passed 26 × 128 differential comparisons at `-O2`. A temporary integration after `history.h` in `checked.h` also passed at `-O0`. Coverage includes invalid structures, all operations, independent boundary expectations, nonconsecutive parameter numbers and the 160-node limit.
