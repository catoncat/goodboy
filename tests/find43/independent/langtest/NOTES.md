# Application fixtures

Compile files separately. With no arguments each demonstrates in-range and out-of-range calls. Supply repeated groups of decimal u32 arguments for one output line each.

| File | Arguments | Result |
|---|---|---|
| bikeshare.boy | Minutes, vouchers | 65 cents per started quarter hour, capped at 520 cents |
| warehouse.boy | Aisle, shelf, level | Location code, 65535 for invalid |
| printshop.boy | Small, medium and large poster counts | Wrap total milliliters to u32, then round up to 250 ml cans |
| helpdesk.boy | Tickets, agents | Load class 0–3, short-circuiting division when no agents |
| roster.boy | Day, shift | Four shifts daily, wrapping u32 count, nine rotating groups, invalid shift returns 0 |
| museum.boy | Weekday, hour, visitors | Monday is 0, last hour Wednesday is free, closed returns 0 |

Run here with an executable, its directory or a directory containing build/goodboy.

```sh
nice -n 15 python3.11 -B check.py /path/to/goodboy
nice -n 15 python3.11 -B check.py /path/to/original/goodboy --strip
shasum -a 256 -c freeze.sha256
```

Contracts remain by default. For the original 0.4.3-dev snapshot the second command removed discover and over in temporary copies. Run and release passed independent Python formulas for all six applications over 11,624 domain points and 237 outside. The no-argument demos also passed. This baseline check excludes discovery optimization.
