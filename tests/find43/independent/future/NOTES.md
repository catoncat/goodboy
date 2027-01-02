# Validating first-match specifications

Run `nice -n 15 python3.11 -B -S check.py` here. Success prints only `PASS`. Verify source integrity with `shasum -a 256 -c freeze.sha256`.

`hidden.tasks()` regenerates tables from independent formulas. The checker parses the expression subset using snapshot precedence, u32 wraparound and short-circuit semantics. It exhaustively validates the first true candidate, evaluation safety, specification constraints and table uniqueness. The set uses no compiler, solver or performance-based filtering.
