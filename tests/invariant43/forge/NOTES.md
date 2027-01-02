# A bounded adversary for fitted gates

Use `forge_short.boy` with the existing queue, edit and gate definitions. Call `forge(w,expr,cut)` or `forge_stats(w,expr,cut,new u32[6u])`. No word solver, bound on word length, outside model or Python code enters the proposal or certification path.

## Reproduce on the original 100 lessons

Run `python3 -B review.py /path/to/racce` with the kit built. If the source was moved, add its path as the second argument. The script compiles in a temporary directory beside itself and needs `driver.boy`. The final column in `review.txt` measures milliseconds per 100 worlds, including process start, parsing and serialization, median of five runs. It excludes compilation, independent checking and later search. Five gates share the same 100 lessons.

The native program collects possible incoming actions for each old position. It proposes copied transition rows, mutations of one arbitrary successor, and two-state machines suggested by incoming actions. There are at most three proposals per constrained origin on average. For each proposal, it closes pairs of positions reached by one old start and the new start under the same word, beginning with the empty word. It collects the possible positions of the new start whenever the old start is at its specified target. It only issues a new requirement if that set has exactly one element after exhaustive closure. Zero choices, conflicts and exhaustion of the read budget reject the proposal.

Every word satisfying the old conjunction meets the designated old requirement, hence the new one. No existing edge or requirement changes. Appended copies cannot reach one another. The implication survives disjoint renaming, proving equality of the full accepted language even for unsatisfiable worlds. Using a single old requirement as witness can miss consequences of several requirements taken together.

The planner can reuse a certified proposal. It greedily rewards progress across the supplied threshold per position added, preserving the first crossing or just the first proposal if no crossing occurs. At most 12 new positions, at most 64 total, at most 300,000 transition-table entries read in generation and closure, plus at most 768 for rendering. The read count excludes goal lookups, queue entries, arithmetic and writes. Two reusable 4,224-entry u32 arrays hold pending pairs and visitation tags. The six counters are transition reads, closure attempts, certified proposals, appended requirements, appended requirements proposed without directly copying a row, and branch changed.

## Findings

Independent `proof.py` certifies all 500 pairs across five gates. Another product check categorizes each appended requirement. Nonempty takes precedence over equivalence to an old individual requirement. Every chosen requirement is nontrivial. For the last gate, 221 of 300 requirements have an old single-requirement language, 10 accept precisely all nonempty words, and 69 have another language. Counts include repeats.

Lesson 6 (one-based) has 25 positions and 5 letters. No a or b edge ends at 0, and the old constraints require position 0 to end at 0. The program binds a fresh position 25 to itself. Both fresh states move to 26 on a/b and to 25 on c/d/e. This condition accepts the empty string and all words ending c/d/e. It differs from every old individual requirement. The old solution bdee still works. The final gate score changes from 3×10−25 = 5 to 4×10−26 = 14 across the cutoff of 12.

Branch flips are 32, 38, 85, 66, 93. Copies alone produce 32, 38, 75, 66, 80. Allowing a copy or a generic nonempty requirement with the same closure check recovers every full-method branch decision. Suppressing mutations or increasing to 256 proposals also reproduces all 314 flips. The more informative constraints do not improve this objective. The gate sees state and target counts only. Different transition structures might affect downstream solver work, which this test does not measure. This is a development observation. No blind validation or optimality claim is made.

For provenance, `forge.boy` is the first seeded 256-proposal version and `forge_unit.boy` is intermediate. Initial greedy progress per proposal gave 22 changes for gate 1 (the second gate), worse than 38 with copies alone. Charging progress per added position corrected that regression. `review.py` generates the controls for the selected source.
