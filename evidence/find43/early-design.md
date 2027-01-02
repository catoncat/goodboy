# One item distinguishes two contracts

The first design fitted a prewritten packing function. Independent prototypes tried equivalent replacement and an additional acceptance predicate. Rounding down by mistake exposed the difference. A function matching all 257 inputs can still report zero cartons for one item.

Ordinary `discover fn` preserves an existing computation pointwise in its domain. To ask for the smallest count that fits, use `first` with a capacity constraint. The language selects the earliest feasible value in the bounded natural order. This avoids maintaining separate implementation and minimality checks.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

At capacity 10, the first unsatisfiable input is 221. Increasing the upper bound from 23 to 27 admits 26 boxes and restores coverage of the declared domain. The out-of-domain call with 263 items still needs the bound raised to 28. The author remains responsible for the constraints, range, arithmetic and preference order.
