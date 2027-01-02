# Two-day black-box checks

From the project root pass the compiled town executable to the checker.

```sh
python3 -B tests/quay43/checks.py build/quay
```

Each process starts with zero known notes. The script supplies scenarios and possible replies, then independently rebuilds stock and cash from recipients, goods and prices. It imports neither the world nor the compiler. It checks permission before selling a reservation, consent to substitutions, single delivery, closing donations, restocking and both residents' return visits. Even a control that deliberately breaks a promise must record the consequences.

The main matrix covers 2,880 complete runs. Vary only the holder's intention, reachable location, buyer's willingness to substitute or retained memory. Compare every event up to disclosure of that difference. The 5,280 paired prefixes reuse scenarios, so they are not independent samples.

Another 144 triples replay identical advice and latency. Check agreement between external and recorded replies, no calls from monitoring alone, and no release by an advisor on the resident's behalf. The checker simulates the advisor offline. It also tests empty, malformed, expired, duplicate and mismatched replies and identity checks. The 3,321 complete runs exclude query-only and expected-error inputs. These cases cannot rule out leakage under arbitrary policies or inputs.
