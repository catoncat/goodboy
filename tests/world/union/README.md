# A second trip to the oven

[Delta Union](../../../examples/delta_union.boy) changes one output in `Order` and adds `Deliver`, an intermediate step with no terminal reward. It uses the original 40 actors, radius four, three-step search, 180-extension limit and [host](../../../examples/delta_run.boy).

An oven buys one grain for two coins and authorizes one repeat from that supplier. When its grain runs out, the supplier can spend a turn and one grain to collect the same price and earn one shift. Each trip consumes one authorization. The oven chooses its original supplier, the supplier decides whether to return, and no funds are reserved. The repeat terms are automatic. The oven has no second veto.

The original `Learn` still costs two shifts. A field owner has no other field within reach, so every one of their shifts now has a specific customer. Learning still cannot move a field into range for `Crew`.

## Run

From the repository root with an existing compiler, run the following in a shell.

```sh
(
    set -e
    d=$(mktemp -d)
    trap 'rm -r "$d"' EXIT
    build/goodboy release "$d/town" examples/delta_union.boy examples/delta_run.boy
    "$d/town" 1 1 40 2 1
)
python3 -B tests/world/union/check.py build/goodboy --full
```

For a short check, omit `--full`. [Nine small cases](terms.boy) cover payment, grain, oven, empty stock, missing or misdirected permission and a supplier who prefers to buy lunch. The [checker](check.py) uses the [exchange judge](../delta.py) to verify committed writes. It separately tracks orders, purchases, oven stock and field owners' shifts.

The existing `regular` edge is safe to reuse **in this layout**. Only ovens have bread, and no two ovens can reach one another. A bread purchase points to an oven. A grain order points from an oven to a non-oven. Even when two neighbors trade both ways, the counters are distinct. A layout with neighboring ovens would need the two uses separated.

## One history

At seed 1 and oven offset 2, oven 17 orders from supplier 15 on day 1 and oven 12 orders from 15 on days 5 and 7. Supplier 15 delivers to 12 on day 9 and to 17 on day 10. Both plans aim to buy food. Both ovens bake the delivered grain on day 10. On day 11 the supplier spends the two shifts to learn. All eight field owners learn in this run, up from zero. Meals fall from 802 to 774 and the lowest individual count falls from 11 to 8.

## Paired checks

After development on seeds 1–8, the same four programs ran on seeds 9101–9108 with oven offsets 1, 2, 3, 4 repeated twice. Each ran 96 days with credit, retries and no interruption. Counts are totals across eight towns.

| Rules | Owners trained / 64 | Others trained / 256 | Deliveries | Meals | Clipped searches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0 | 233 | 0 | 6,259 | 7,348 |
| Issue rights only | 0 | 233 | 0 | 6,259 | 7,348 |
| Search Deliver without issuing rights | 0 | 250 | 0 | 5,993 | 10,285 |
| Issue rights and search Deliver | 59 | 252 | 296 | 6,141 | 10,222 |

Ovens baked 292 of the 296 deliveries before taking any other grain. The full change increased meals in three towns and decreased them in five against the original. Compared with searching an unusable delivery, it increased meals in six and decreased them in two. Even an unusable step can crowd out other plans under a search limit.

At seed 1 with a limit of 4,096, no search clipped. The original and the unusable step produced identical actions and 804 meals. Active delivery produced 792 meals, raised the individual minimum from 9 to 12 and trained all eight owners.

## A missed opportunity

At seed 9101, supplier 25 starts day 35 with two grain and no shifts. Ovens 21 and 26 both have money, empty grain stores and outstanding orders. Yet 25 finishes day 96 without a single shift. The [two-order test](terms.boy) isolates the choice. It gives each oven exactly two coins and one outstanding order. With 180 extensions the supplier runs out of search before finding a plan. With 4,096 the supplier finds `Deliver → Deliver → Learn` and commits the first trip. The test compares the same opening state, so earlier changes in trade cannot explain the difference.
