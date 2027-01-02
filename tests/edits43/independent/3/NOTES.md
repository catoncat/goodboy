# Longest run of pages needing manual transcription

## Specification and predictions before compilation

A duplex scanner gives each side a score. Zero marks a blank reverse side, 1 through 79 require transcription, and 80 through 100 are usable. Ignore blanks in order. An accepted page ends a run of manual work. Reviewers can change any score, and the scanner can append or drop the last side. Report the longest run after every operation, including an unfinished run.

Use one instruction per line. `+ score` appends, `= index score` corrects a zero-based index and `-` drops the last side. Report the empty roll first. Removing from an empty roll leaves zero. Removing the last side preserves earlier corrections.

- Appending `32 79 0 80 25 0 17 2` should yield `1 2 2 2 2 2 2 3`. Set index 3 to 0, 79 and 80 in turn for **5, 6, 3**. A blank joins two runs, a low score also counts that page, and an accepted score splits the runs.
- Set index 4 to 80, pop, set indices 3 and 4 to zero in turn, then pop again. Expect `2 2 2 3 2`. Initially tied peaks must survive edits that affect only one side.
- `[32,79,0,80]` and `[80,32,79,0]` both read 2. Append 25 to get 2 and 3 respectively. The two maxima alone lose the boundary information.

We expected the conditional counter and maximum loop to qualify for incremental execution under EDITS.md. Inspect the selected plan. The independent Python oracle removes blanks from the full sequence after every operation, splits at accepted pages and takes the maximum run. Check default and forced batch modes.

## Results

`build/goodboy check --explain tests/edits43/independent/3/transcription.boy` passed on the first attempt. Both modes matched the hand predictions on `bridge.in` and all 14,228 Python readings including the empty roll. There were no compilation or result discrepancies.

| Operation | Count |
| --- | ---: |
| Append | 1,992 |
| Correct | 10,241 |
| Remove, including empty | 1,994 |
| Total | 14,227 |

The default explanation was

```text
  scan longest_manual: unit counter with maximum, 4 words per segment
edit longest_manual: 4 words/node, ordered point updates
```

Forced batch still prints the same `scan` line. The checker reads the `edit` line in each run to distinguish ordered point updates from replay.

```text
edit longest_manual: batch replay, explicit baseline
```

The suite enumerates all 364 rolls of length 0 through 5 over 0, 79 and 80. At each position try all three edits and restore the score. A 129-side roll has 18 low scores on the left, 19 on the right, 91 blanks and one accepted page between them. Editing only index 64 gives 19 → 37 → 38 → 19. Seed 2917 adds 800 mixed edits before emptying the roll.

## Reproduction and limits

From the repository root use `sh tests/edits43/independent/3/check.sh` or `GOODBOY="$PWD/build/goodboy" sh /absolute/path/to/repo/tests/edits43/independent/3/check.sh`. Both were rerun with Python 3 and the local compiler environment. Run the short case with `build/goodboy run --explain tests/edits43/independent/3/transcription.boy < tests/edits43/independent/3/bridge.in`.

The program assumes valid scores, indices and commands. Malformed input, bounds handling and very long histories were outside scope. The explanation identifies the selected path. There is no timing or independent complexity proof. The test covers this particular counter and maximum.
