# Test flashes before a group portrait

Four labeled flashes contain a known multiset of battery charges 0–3 in unknown order. Complete the requested lit exposures before the deadline from every distinct permutation.

| Action | Ticks | Effect |
|---|---|---|
| Test a flash | 1 | Empty reports dark. Otherwise consume one unit and report spent if empty afterward, ready otherwise. No portrait. |
| Expose with flash | 1 | Silently consume one unit and take a picture. Illegal if the battery might be empty. |
| Charge tray | Parameter | Add one unit to each, capped at three, without feedback. |
| Expose under studio lighting | Parameter | Take a picture without battery use or feedback. Includes setup and reset. |

Testing consumes usable energy. Even ready guarantees only one further flash in general. Charging can merge different states. Minimize worst-case tests subject to guaranteed completion, then prefer earlier IDs.

## Inputs and oracle

Rows give charge string, goal, deadline, tray cost, studio cost and action permutation. Preserve leading zeros in first and last fields. IDs 0–3 test, 4–7 expose with the corresponding flash, 8 charges and 9 uses studio lighting. Neighboring rows reverse IDs.

With 0333, two pictures and three ticks, test any flash. If lit it has two charges left. Otherwise the other three are full. A single test suffices without identifying the empty battery in every branch. With 0123 at seven ticks two pictures need no tests but three cannot be guaranteed.

Run `nice -n 16 python3 -B tests/refine43/held/blind1/judge.py build/goodboy` with optional memory. The independent Python oracle keeps all original permutations and subsequent charges even after convergence. Increase test allowance from zero, requiring every possible reply branch to work. Recompute each local optimum, restore the earliest action and check time, legality and full output. Supply only public parameters and requested answers. Test interruption and unknown replies per distinct prefix.

The baseline covered 12 pairs or 24 cases. Six were infeasible. Worst counts 0, 1, 2, 3 occurred in 4, 2, 6, 6 cases. There were 196 replays, 40 interruptions and 40 unknown replies within one mechanism.

## Frozen memory

```sh
nice -n 16 python3 -B tests/refine43/held/blind1/judge.py build/goodboy evidence/refine43/study/rebuild.mem --plans
```

Omit `--plans` for controller only. The [record](../../../../evidence/refine43/held/blind1.log) samples standalone plans on rows 3, 4, 5, 7, 13 and 21, covering one rejection and zero through three observations. Compile successful plans separately and feed only requested answers. Check all starts and query prefixes. The 82 plan paths are a subset of 196 controller replays.
