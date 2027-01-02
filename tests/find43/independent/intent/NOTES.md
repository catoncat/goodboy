# Validation of Goodboy `first`

Each `.boy` file runs independently. Each input line contains space-separated decimal `u32` values and produces one result.

| File | Inputs in order | Output |
|---|---|---|
| archive.boy | Page count | Exponent of the smallest power of two that fits the file |
| ports.boy | Occupied mask, maintenance mask | Lowest free port number |
| contact_sheet.boy | Photo count, extra rows permitted | Fewest columns that fill whole rows |
| badge.boy | Station, gate, sequence number | Decimal check digit of the weighted sum |
| shuttle.boy | Arrival minute, canceled departure, idle minutes between departures, timetable phase | Earliest minute available to board within the window |

Run in this directory with the absolute path to the toolchain.

```sh
GB=/absolute/path/to/goodboy
nice -n 15 python3.11 -B first_test.py "$GB"
printf '48 2\n' | nice -n 15 "$GB" run contact_sheet.boy  # 16
```

The full check runs default mode and `--discovery=source` separately. Each mode covers all 7,281 in-domain points, 19 valid out-of-domain points, 10 out-of-domain errors, 3 positive boundary cases and 24 required compilation failures. The domain product limit in SPEC is 4,096. The tests also cover the 1,048,576 limit on the product of domain size and candidate count. Counterexample diagnostics must contain decimal coordinates, with no restriction on wording.

The original snapshot lacked the new syntax. Append `--loops` to the Python command to replay the ordinary-function loop control. It passed 7,300 results, 10 runtime errors and 3 positive cases. Ordinary loops separately confirmed no solution at 37 and (11, 13), division by zero at 39 and an out-of-range shift at 23. Decreasing each axis individually by one succeeded. The snapshot leaves the new syntax and compilation rejections to integration testing. The full check never switches to the loop control automatically.
