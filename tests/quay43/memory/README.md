# Learning where to call

A note says the writer used to be at the workshop and is now at the dock. The shopkeeper called the workshop. Can one correction teach a new phrase without losing earlier correct answers?

This development diagnostic followed inspection of the errors. It uses no held-out questions. It tests only contact location. Permission to trade requires personal confirmation.

## Reproduce

Run from the project root. Skip the first line if the kit is built.

```sh
make -s -j1 kit
python3 -B tests/quay43/memory/lesson.py
python3 -B tests/quay43/memory/lesson.py | cmp - tests/quay43/memory/lesson.txt
```

The script uses Goodboy and the Python 3 standard library offline, builds two programs serially in a temporary directory and cleans up. The second line prints results. The third reruns and byte-checks the [record](lesson.txt). Each change triple gives a one-based row, old answer and new answer.

| File | Purpose |
|---|---|
| [Course](../course.tsv) and [development cases](../dev.tsv) | 24 verified contacts and 16 separately scored notes |
| [Initial](../first.boy) and [revised](../../../examples/route.boy) programs | Reconstruct a decision from history in Goodboy |
| [Fragment search](lesson.boy) | Find the shortest contiguous correction in this process |
| [Checker](lesson.py) | Generate stress cases, send data, verify minimality and compare answers |

## What the program learns

The task supplies the places, output semantics, text comparison, abstention threshold and scoring. Code 0 means no reliable contact or an explicit request for privacy, 1 the dock office, 2 the workshop, 3 the post office and 4 uncertainty. Referral calls no service here and earns no credit.

Without a preset dictionary, `route` selects a frequent pair of adjacent characters distinctive to each location. It looks for nearby characters indicating actual presence or a misleading reference. Locations share these cues. For a single candidate, the revised version also considers recurring characters from no-contact examples. Without a recognized marker it tries longer old fragments. It defers on weak evidence. It rereads the course each run and targets small collections of short valid UTF-8 notes.

| Revised program's history | Correct | Wrong | Deferred |
|---|---:|---:|---:|
| Empty, 16 development cases | 0 | 0 | 16 |
| First 4 | 9 | 0 | 7 |
| First 12 | 10 | 1 | 5 |
| All 24 | 12 | 0 | 4 |
| Leave one out across the 24 course notes | 11 | 0 | 13 |

Adding eight notes gave both new successes and a new error. All 96 predictions followed relabeling across six permutations paired with six character substitutions. This checks surface encoding only. Conflicting confirmations for identical notes lead to deferral.

## Trade-offs

The 126 stress cases combine a few templates with three places. `@` and `#` denote different places. The generator assigns labels, for example treating an illuminated workshop as evidence of presence. Real life provides no such guarantee. Cases share templates.

| Version | 16 development cases, correct / wrong / deferred | 126 stress cases, correct / wrong / deferred |
|---|---:|---:|
| Initial | 12 / 0 / 4 | 58 / 20 / 48 |
| Revised | 12 / 0 / 4 | 39 / 6 / 81 |

The development set hides the trade-off. The revised version treats single locations, competing evidence and unfamiliar phrasing more cautiously. It makes 14 fewer errors but loses 19 correct answers and defers 33 more cases. This may be costly if nobody answers.

## One correction, three memories

After freezing `route`, all six errors involved a former location followed by a current one. After a manual trial of the current-location clause, the compressor received only the course and first verified failure (workshop to dock). It scans contiguous fragments by increasing character length, then left to right. It stops when adding a fragment fixes that case, without consulting other cases. The correction can have at most 32 characters and needs one free course slot.

| Temporary dock example | Stress, correct / wrong / deferred | Development, correct / wrong / deferred |
|---|---:|---:|
| Complete sentence | 39 / 0 / 87 | 10 / 0 / 6 |
| Selected four-character fragment | 45 / 0 / 81 | 12 / 0 / 4 |
| Drop one more character | 39 / 6 / 81 | 12 / 0 / 4 |

The full note made the phrase meaning “I am at” a negative cue, losing six stress and two development answers to deferral. The shorter prefix transferred across places. It fixed all six permutations while preserving the other 120 stress cases and all 16 development results. One further deletion restored all six errors.

This is within-template transfer after known failures. New phrasings may behave differently. A learned fragment supplies a tentative cue only. It cannot certify a visit, promise or transaction. The default course is unchanged.
