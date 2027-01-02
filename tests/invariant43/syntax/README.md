# Discovering answer-preserving wiring

Each candidate has six integers. Each output can copy or negate any of six input bits or emit 0 or 1. These 14 choices allow repetition and mixing actions with targets. No explicit rename instruction is supplied.

Run here with ROOT set to a built Goodboy checkout.

```sh
OUT=$(mktemp -d)
python3 -B challenge.py "$ROOT" "$OUT"
python3 -B crosscheck.py "$ROOT" "$OUT"
```

## Exhaustive small search

[discover.boy](discover.boy) enumerates 14⁶ = 7,529,536 rewrites for two states, two actions and fully specified targets. Six bits encode the two successors of a, two of b and the required final positions. Compare synchronized words from every start in both worlds, at most 16 joint states. The first acceptance discrepancy gives a shortest witness. Exhaustion without discrepancy proves all-length equivalence.

Only [0,2,4,6,8,10] (identity) and **[3,1,7,5,11,9]** survived all 64 worlds. Integer division by 2 selects the input and the low bit negates it. The latter swaps adjacent bits and negates both, including targets. In [raw.log](results/raw.log), each cut gives original graph, survivors, one rejected ID, rewritten graph and witness. Decode after the highest binary 1 with 0 for a, 1 for b and a lone 1 for empty. Most programs failed on one example. The total was 7,783,686 program/world checks.

[crosscheck.py](crosscheck.py) grows one output wire at a time. A prefix fails if any input lacks a compatible equivalent output world. Exactly two prefixes survive each layer under full language comparison. Comparing shortest answers alone gives the same two final candidates. The stronger test adds no demonstrated filtering benefit here. [Results](results/crosscheck.txt)

## Adding a third state

[lift.py](lift.py) infers the shortest repeated wiring unit under translation, length 2 for the nonidentity. Each existing output has three responses to the new symbol. A new output chooses one of three inputs and an arbitrary output for each value. There are 3² × 3 × 3³ = 729 extensions. Reusing the inferred unit is an assumption.

Across all 3⁹ = 19,683 three-state worlds, synchronized all-word verification leaves only `((1,(1,0,2)), (0,(1,0,2)), (2,(1,0,2)))`. World 262 separates the last two candidates using b alone. [Eliminations](results/growth.csv)

Invert source wires to derive φ. Positions 0 and 1 exchange, 2 stays put. Every truth table also matches this mapping, establishing a relabeling. Keeping further symbols fixed extrapolates beyond the proof.

## Challenging prior experience

[challenge.py](challenge.py) extends the third wire by identity and tries arbitrary bindings to old states. Rederive φ and check bijectivity, all transitions and goals under `T′(φ(x)) = φ(T(x))` and `G′(φ(x)) = φ(G(x))`. Wildcards map to themselves. Induction on length proves all finite answers agree independently of search success.

Keep the first binding changing the physical start chosen by rule 5576, or the first candidate if none does. Across 7,796 checks, 49 of 100 old exercises changed first counterexample. Exercise 2 bound 0 and 10. The first selected start changed from original 2 to original 10, retaining `bcead` but raising reads from 1,934 to 4,154. Original Goodboy and independent full-mapping BFS checked every retained variant. Reads changed from 282,133 to 289,632 with 28 decreases, 45 ties and 27 increases. Counts exclude exploration and certification. [Per-case data](results/challenge.csv) · [Summary](results/summary.txt)

The initial enumeration, truth checker and final solving run in Goodboy. Python handles growth, binding, certificates and cross-checking. Wiring primitives, truth semantics, expansion and proof were supplied. The successful wiring was rediscovered. This does not exhaust rewrites at arbitrary sizes.
