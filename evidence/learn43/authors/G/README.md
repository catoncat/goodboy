# Applied integer task sets

Only the evaluator sees this directory. The context table itself reveals structure. Solvers receive sampled data.

## Construction

The two fixed sets translate practical rules into integer mappings with scenario-specific signs, thresholds and units. The first problem is fixed in each set. Other tasks interleave categories and operation counts. Times and profits can be negative. Each row defines its own x and y. A means absolute value, M maximum and N minimum. Subtraction associates to the left.

The standalone `bank.py` exports `problems(split, seed)`. Split is 1 or 2. The fixed bank ignores the unsigned 32-bit seed and returns a fresh list. Row numbers are one-based.

## Checks

Run `nice -n 15 python3 -B verify.py` here. It parses prefix expressions character by character, evaluates every node over the full domain, checks bounds and detects duplicate tables. An independent infix tree checks the definitions on a 9×9 grid, including both-axis dependence and concentration at one value. Sampling 12 distinct small-grid points used seed 1781 for 64 development rounds and seed 94213 for 256 final rounds. The checks count draws distinguishing every problem and the minimum number distinguished by any draw. Separability within this bank cannot guarantee uniqueness against arbitrary candidate programs. No external bank was inspected. Verify the snapshot with `shasum -a 256 -c freeze.sha256`.

## Set 1

| No. | Category | Task | Quantity | Definition |
|---:|---|---|---|---|
| 1 | schedule | Shift handover | Use the later completion time and add any gap beyond one tick. | `M(x,y)+M(0,A(x-y)-1)` |
| 2 | geometry | Street pickup | Find the shorter grid walk from (x,y) to either (1,0) or (0,−1). | `N(A(x-1)+A(y),A(x)+A(y+1))` |
| 3 | game | Team cards | Take the product of two signed cards less their absolute difference. | `x*y-A(x-y)` |
| 4 | timing | Clock offset | The second clock starts one tick late and advances two ticks at once. Find the absolute discrepancy. | `A(x-y-y-1)` |
| 5 | physics | Braking | Sum squared velocities and add the faster absolute speed as margin. | `x*x+y*y+M(A(x),A(y))` |
| 6 | billing | Bridge toll | Charge both daily flow magnitudes, refunding the smaller flow above one unit. | `A(x)+A(y)-M(0,N(A(x),A(y))-1)` |
| 7 | control | Speed limit | Clamp signed speed x to the magnitude limit given by absolute y plus one. | `M(0-(A(y)+1),N(x,A(y)+1))` |
| 8 | inventory | Restocking | Use the lower store balance plus the positive part of their combined balance. | `N(x,y)+M(0,x+y)` |
| 9 | geometry | Diagonal streets | Add the distance of x+y from zero to the distance of x−y from one. | `A(x+y)+A(x-y-1)` |
| 10 | settlement | Guaranteed settlement | Choose the better of x and squared y less a one-unit fee. | `M(x,y*y-1)` |
| 11 | physics | Work after calibration | Increase force x by one and decrease displacement y by one before multiplying. | `(x+1)*(y-1)` |
| 12 | game | Dart penalty | Subtract squared distance to the vertical axis and distance to the horizontal axis from x+y. | `x+y-x*x-A(y)` |
| 13 | billing | District surcharge | Charge absolute net usage plus the lower usage if both are positive. | `A(x+y)+M(0,N(x,y))` |
| 14 | routing | Return route | Travel along a line from 1 to x, then y, then zero. | `A(x-1)+A(y-x)+A(y)` |
| 15 | control | Two probes | Take the smaller of x and adjusted y+1, then subtract the raw discrepancy. | `N(x,y+1)-A(x-y)` |
| 16 | game | Wind correction | Keep the score gap or reverse it with a wind adjustment less one. Take the higher score. | `M(x,y-x-1)` |
| 17 | inventory | Stock loss | Merge two balances and lose the smaller absolute quantity in transit. | `x+y-N(A(x),A(y))` |
| 18 | geometry | Fence area | Use the magnitude of the first projection plus one as width and the second magnitude as height. | `(A(x)+1)*A(y)` |
| 19 | physics | Offset springs | Sum squared displacements of x and y from rest positions 1 and −1. | `(x-1)*(x-1)+(y+1)*(y+1)` |
| 20 | schedule | Late delivery | Start with the earlier delivery time. Add lateness beyond 1 for x and twice lateness beyond 0 for y. | `N(x,y)+M(0,x-1)+M(0,y+y)` |
| 21 | game | Target line | Score twice the horizontal coordinate less the vertical distance from the parabola. | `x+x-A(y-x*x)` |
| 22 | billing | Energy return | Charge positive increments and credit the larger reverse flow once. | `M(0,x)+M(0,y)-M(0,0-N(x,y))` |
| 23 | geometry | Two scales | Use the shorter distance to x+y=1 or x−y=0, scaled by the square root of two. | `N(A(x+y-1),A(x-y))` |
| 24 | physics | Collision index | Subtract the slower speed from squared relative velocity. | `(x-y)*(x-y)-N(A(x),A(y))` |
| 25 | settlement | Profit sharing | Take the higher profit and subtract any combined loss. | `M(x,y)-M(0,0-(x+y))` |
| 26 | control | Biased tracking | Move as close as possible to request x within one unit of center y. | `N(y+1,M(y-1,x))` |
| 27 | game | Back to back | Use the lower score, adding the absolute product only for opposite signs. | `N(x,y)+M(0,0-x*y)` |
| 28 | inventory | Packing reserve | Reserve both absolute adjustments and the larger magnitude once more. | `A(x)+A(y)+M(A(x),A(y))` |
| 29 | physics | Torque | Apply force y at x about pivot −1 and subtract the force magnitude. | `(x+1)*y-A(y)` |
| 30 | schedule | Race start | Start when both signal and readiness conditions hold. Add absolute readiness time plus one. | `M(x,y)+A(y)+1` |
| 31 | geometry | Signed trapezoid | Double the signed area, using the absolute base difference plus one as height. | `(x+y)*(A(x-y)+1)` |
| 32 | billing | Price correction | Pay y and add three times the excess of agreed price x over y. | `y+M(0,x-y)*(1+1+1)` |
| 33 | game | Diagonal escape | Score horizontal progress and vertical retreat, plus the distance of the product from one. | `x-y+A(x*y-1)` |
| 34 | routing | Parallel inspection | Take the longer of the two trips, allowing an extra check tick for the second. | `M(A(x),A(y)+1)` |

## Set 2

| No. | Category | Task | Quantity | Definition |
|---:|---|---|---|---|
| 1 | billing | Two meters | Settle the net total and add the larger magnitude above one as peak charge. | `x+y+M(0,M(A(x),A(y))-1)` |
| 2 | geometry | Grid shelter | Reach (−1,1) in the fewest equal-cost steps in eight directions. | `M(A(x+1),A(y-1))` |
| 3 | game | Combo energy | Multiply first energy by total energy, then subtract the second magnitude. | `x*(x+y)-A(y)` |
| 4 | physics | Potential change | Subtract starting potential from ending potential on a quadratic surface. | `y*y-x*x` |
| 5 | schedule | Shared gate | The first arrival occupies at least one tick. The second stays for the absolute arrival gap. | `M(x+1,y)+A(y-x)` |
| 6 | control | Dead zone | Reduce control x by the amount the combined reading magnitude exceeds one. | `x-M(0,A(x+y)-1)` |
| 7 | inventory | Stock planning | Cover both shortages and add containers for the absolute imbalance. | `M(0,0-x)+M(0,0-y)+A(x-y)` |
| 8 | billing | Delivery rates | Choose between x plus travel distance and twice x plus one. | `N(x+A(y),x+x+1)` |
| 9 | geometry | Relay | Take the longer trip from x to −1 or y to 1, plus the original separation. | `M(A(x+1),A(y-1))+A(x-y)` |
| 10 | physics | Drag | Subtract velocity times its magnitude from applied force y. | `y-x*A(x)` |
| 11 | game | Judge veto | Cap the total score at the lower score squared less the absolute difference. | `N(x+y,N(x,y)*N(x,y)-A(x-y))` |
| 12 | routing | Oblique bridge | Sum the lengths of signed legs x+2y and y−1. | `A(x+y+y)+A(y-1)` |
| 13 | settlement | Position insurance | Keep the better result and reward the positive part of the worse result. | `M(x,y)+M(0,N(x,y))` |
| 14 | physics | Coupled axes | Sum squared displacements and subtract the product of the coordinates. | `x*x+y*y-x*y` |
| 15 | geometry | Rectangle margin | Compute the signed Chebyshev margin around an origin-centered rectangle of half-width 1 and half-height 2, positive outside. | `M(A(x)-1,A(y)-(1+1))` |
| 16 | inventory | Lease credit | Charge old and new stock magnitudes, refund the smaller one and add the change magnitude. | `M(A(x),A(x+y))+A(y)` |
| 17 | schedule | Two vehicles | Both move at unit speed toward 1. Find the first arrival. | `N(A(x-1),A(y-1))` |
| 18 | game | Matching signs | Double a positive card product and subtract the absolute sum of the cards in all cases. | `x*y+M(0,x*y)-A(x+y)` |
| 19 | control | One-step tracking | Move at most one unit from x toward y and report the signed remaining error. | `M(0,y-x-1)-M(0,x-y-1)` |
| 20 | billing | Time tiers | Charge the lower price, the positive part of the live price and the magnitude of their sum. | `N(x,y)+M(x,0)+A(x+y)` |
| 21 | geometry | Intercept | Find the vertical intercept of a line of slope x through (x+1,y). | `y-x*(x+1)` |
| 22 | physics | Two cables | Multiply the greatest positive extension, or zero, by the magnitude of total extension plus one. | `M(0,M(x,y))*(A(x+y)+1)` |
| 23 | game | Gate pursuit | Take the attacker's distance to zero, less twice the defender's distance and the gap. | `A(x)-A(y)-A(y)-A(x-y)` |
| 24 | settlement | Dividend threshold | Add the higher profit above one to the first department's result. | `x+M(0,M(x,y)-1)` |
| 25 | routing | Turn cost | Travel from x to y then to −1 with double unit cost on the first leg. | `A(x-y)+A(x-y)+A(y+1)` |
| 26 | inventory | Warehouse selection | Ship the magnitude of combined balances from the better-stocked warehouse. | `M(x,y)-A(x+y)` |
| 27 | physics | Constant acceleration | Find twice the signed displacement at initial speed x and acceleration y over absolute x time units. | `(x+x+y*A(x))*A(x)` |
| 28 | control | Signal shaping | Multiply signal and reference, bias by one and take the magnitude. | `A(x*y+1)` |
| 29 | game | Overtime score | Choose the better round less one or the magnitude of the sum less the lower score's magnitude. | `M(M(x,y)-1,A(x+y)-A(N(x,y)))` |
| 30 | geometry | Parabolic bandwidth | Add vertical distance from y=x² to horizontal distance from 1. | `A(y-x*x)+A(x-1)` |
| 31 | billing | Bill cap | Cap the net amount at the smaller magnitude plus one. Refund negative totals as-is. | `N(x+y,N(A(x),A(y))+1)` |
| 32 | schedule | Batch queue | At the later arrival, wait the magnitude of the earlier arrival time. | `M(x,y)+A(N(x,y))` |
| 33 | game | Adjacent pieces | Add the distance of the pieces' separation from one to the product of their positions. | `x*y+A(A(x-y)-1)` |
| 34 | geometry | Two projections | Add the first projection's magnitude to the distance of y from that magnitude. | `A(x)+A(y-A(x))` |
