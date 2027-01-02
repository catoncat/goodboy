# Dated observations

A notebook records one observer's knowledge. Import it with `use std.notes;`.
The library has no access to the world or to any other notebook. The caller
decides who can read each book and which statements count as direct evidence.

- `notes_new(subjects, capacity)` accepts subjects from zero through
  `subjects - 1`. Copies refer to the same book. Use `snapshot` to fork.
- `book.jot(who, key, value, since, heard, source, report)` returns an ID
  starting at one. Entries arrive in nondecreasing order of `heard`.
  An invalid subject, full book, zero source or out-of-order arrival returns
  zero without modifying the book. The effective date `since` can move
  backwards or lie in the future.
- `book.recall(who, key, at, asof, report)` keeps only exact matches
  with `since <= at` and `heard <= asof`. The greatest effective date
  wins, with later entries breaking ties. Direct evidence and reports
  occupy separate series. An absent answer has ID zero. Value zero can
  be an ordinary reading.
- `book.recall_without(who, key, at, asof, report, hidden)` excludes
  every entry from one source before choosing a winner. A zero exclusion
  hides nothing. This operation leaves the stored history unchanged.

The [library](../../../stdlib/notes.boy) keeps two leaders per hash bucket.
If the first comes from the excluded source, the second is the best remaining
candidate, even when the excluded source contributed many entries. A leader
may concern a different subject or date. The reader checks the full query
and otherwise follows the bucket backwards. After inspecting k entries,
if log entry k was already too late, at most the first k entries can still
matter. Old cutoffs and collisions can still require linear time.

## Check the trade-off

```sh
make -s kit
python3 -B tests/world/notes/check.py --bench
```

[The oracle](oracle.py) reconstructs answers independently, including
aliases, forked histories, colliding keys, late arrivals and repeated
sources. The two programs must agree with 25,214 expected outputs.
The optional timing stage alternates six runs and checks every result
digest. One local arm64 run gave these median process times in microseconds
for filling a fresh book and making the requested current reads.

| Entries | Reads | Input | Scan | Index |
| ---: | ---: | --- | ---: | ---: |
| 8,192 | 2,048 | 128 series | 96,403.5 | 234 |
| 8,192 | 512 | One repeated source | 21,434.5 | 81.5 |
| 8,192 | 2 | 128 series | 136.5 | 139.5 |
| 1 | 8,192 | One entry | 49.5 | 80 |

The 8,192-entry index reserves 11,268 words in place of a one-word count.
For rare reads the extra allocation and work per write can outweigh faster
queries. The timing excludes process startup and generation of requests.
