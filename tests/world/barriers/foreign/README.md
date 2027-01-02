# Four-station interferometer

## Predictions fixed before the native query

Each argument is a fresh snapshot. The three digits give the stations with one
pulse, one beam and one echo, in that order. A 4 omits that source. There are
125 assignments. No later host writes are allowed. For each assignment the
following table lists every cell that can be positive under some legal sequence
of seek steps, including the empty sequence. All other cells must stay zero.

| Cells | Stations or ordered pairs that can be positive |
| --- | --- |
| pulse | The initial pulse station P, if present |
| exposure, spectrum, thumbnail | Exactly the two neighbors of P, if present |
| sightline | (neighbor, P) for each of those two neighbors |
| beam, echo | All four stations if either wave source is present |
| fringe | All four stations if both wave sources are present |

The oracle explores the entire finite state graph with multiplicity. It allows
every legal choice regardless of planner rank. Every intermediate Capture has
a legal Develop continuation. No guards, prices, capacity limits or clock
conditions constrain these choices. A pulse can be used once. Wave motion
preserves the number of waves until Resolve consumes two. At most one
sightline exists, and at most two waves exist. The largest graph has at most
7 pulse configurations times 40 wave configurations.

- In `044`, stations 1 and 3 can capture the pulse. Neither 0 nor 2 can.
  The unseeded Scatter and Focus cycle stays empty. Moving the pulse to
  station 1 in `144` swaps the two eligible stations.
- In every pulse-only case Glimpse is legal and pays 1. Capture then Develop
  pays 8 in two steps, so the normal planner consumes the pulse without
  producing a thumbnail. The thumbnail stays absent after the pulse is gone.
  Declaring every unobserved cell impossible would be unsound.
- In `404` or `440`, each station can have a beam and can have an echo, at
  different times. No fringe can form. Individual possibilities do not imply
  joint availability. In `401` the second wave makes a fringe possible even
  where neither wave started. Treating a one-wave result as universal fails.
- Reversing field and step declarations and renaming fields and steps preserves
  the table. Neither declaration positions nor names identify causal roles.

## Running the checks

From the repository root, run the existing kit with one of these commands.

```sh
python3 -B tests/world/barriers/foreign/oracle.py build/goodboy --baseline
python3 -B tests/world/barriers/foreign/oracle.py build/goodboy
```

The baseline checks initial values and two ticks of native observations for
both source orders. The second command also inserts a query at
`// BARRIER_PROBE` in temporary copies. Each positive claim must exclude a
cell from the exhaustive reachable set. Unknowns on true zeros are allowed.
The output reports proof coverage separately. A probe row starts with its
three-digit argument, then 44 flags, then three snapshots of 44 counts each.
Within each block, each station contributes pulse, exposure, spectrum,
thumbnail, beam, echo, fringe and its four outgoing sightlines in row order.

## Revising the analysis

The initial query proved 3,160 of the 3,320 invariant zeros. The 160 misses
were all four stations in the 40 snapshots with exactly one wave. In each,
either input to Resolve can arrive, but the same wave cannot supply both
inputs at once. Run the oracle with `--single` to reproduce that analysis.

After inspecting these misses, the revised analyzer searches for a bounded
sum of columns and checks it against every exchange. It finds beam plus
echo. The default command now proves all 3,320 in either declaration order.
The revision was developed on this example. Reordering tests name and
position dependence, not transfer to a new domain.
