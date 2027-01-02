# Two-day black-box checks

`make quay-test` checks the recorded inputs and compares a fresh build with the recorded behavior. In a checkout containing the original experiment it also checks the four historical compiler headers at `a054b565` against the preserved digests. Source kits and shallow clones without that commit report the missing history and still exercise the current compiler.

From the project root pass the compiled town executable to the checker.

```sh
python3 -B tests/quay43/checks.py build/quay
```

Each process starts with zero known notes. The script supplies scenarios and possible replies, then independently rebuilds stock and cash from recipients, goods and prices. It imports neither the world nor the compiler. It checks permission before selling a reservation, consent to substitutions, single delivery, closing donations, restocking and both residents' return visits. Even a control that deliberately breaks a promise must record the consequences.

The main matrix covers 2,880 complete runs. Vary only the holder's intention, reachable location, buyer's willingness to substitute or retained memory. Compare every event up to disclosure of that difference. The 5,280 paired prefixes reuse scenarios, so they are not independent samples.

Another 144 triples replay identical advice and latency. Check agreement between external and recorded replies, no calls from monitoring alone, and no release by an advisor on the resident's behalf. The checker simulates the advisor offline. It also tests empty, malformed, expired, duplicate and mismatched replies and identity checks. The 3,321 complete runs exclude query-only and expected-error inputs. These cases cannot rule out leakage under arbitrary policies or inputs.

## Two decisions on one shelf

Run `sh tests/quay43/contention.sh` after `make kit`. The [test caller](contention.boy) asks the shop twice about the last unreserved loaf before applying either decision. It stages this order in a single thread. Both answers allow the sale. After the first customer pays, the second call to `trade` stops the process with an empty basket. A second run checks stock immediately before the second sale. It reports a conflict and finishes with one sale, zero loaves and six in the till.

The sequential example does not schedule these requests together. This test isolates the gap between permission to act and committing the action. The explicit recheck works for this serialized caller. Concurrent writers would still need to check and update stock as one operation.

## Seven independent choices

Run `sh tests/quay43/pickup.sh` after `make kit`. The [delivery controller](pickup.boy) must ask each customer where to hand over a parcel. Each privately chooses one of two places. Six customers produce 64 starting scenarios and a valid dialogue. Seven produce 128, so the controller rejects the description before the first question. Running the same controller once per customer succeeds for the seven recorded replies.

The test author chose the decomposition. It is valid because customers have separate parcels and each has two ticks. Shared stock or a common deadline with unequal travel times would require a new argument. This checks a limit of the joint model. It does not measure throughput.
