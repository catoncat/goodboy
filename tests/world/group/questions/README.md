# Distinguishing two machines

From the repository root, use a built Goodboy kit and Python 3.11 or later.

```sh
python3.11 -B tests/world/group/questions/check.py
```

Use `--sample` for just hill case 3 or `--csv DIR` to save the replay in a
new directory. The verifier builds temporary release executables and checks
the complete result tables against SHA-256 digests of the original CSVs.

Each question sets switches on a ring. A difference between the two replies
ends the trial. Otherwise the policy sees the common reply, all zeros or
all ones. The open-loop controls use fair bits (`fair`) or cycle through
five densities (`dose`). The primary score counts pairs distinguished by
question 32. Case 0 in each family is an identical pair and never scores.
The report also shows hits by 8 and 64, questions charged through 32
including misses, and set bits in winning inputs through 32.

| Base seed, 24 pairs per row | fair | dose | alpha | beta | loom | echo | echo zeros | echo ones |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [First freeze](plan.md), sea and wind | 16 | 16 | 7 | 6 | 11 | — | — | — |
| [Transfer](next.md), hill and kite | 11 | 11 | 5 | 3 | 11 | 8 | 10 | 7 |

All three initial policies lost to both controls. On transfer the redesign
`echo` also lost to both controls and to its own zero-reply variant. Its
22/24 on sea and wind came after exposure. The three additional seed
offsets measure sensitivity on the same pairs. The protocol describes
in-house cases prepared separately from solver development.
