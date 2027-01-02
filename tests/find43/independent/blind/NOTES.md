# Independent discovery tables

`hidden.tasks()` regenerates tables from independent Python formulas in fixed order, without solver or score feedback. Run here with `SNAPSHOT` pointing to the original toolchain.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B check.py SNAPSHOT
```

Structure, effective arguments, whole-table uniqueness and exhaustive comparison passed. The checker removes discovery annotations and renames functions for combined compilation. The original frontend and runtime evaluate every point. Temporary files under `work/` are cleaned automatically.
