# Which turn is worth replaying?

Two quiet days and a crew shift raised the forecast of repayment from
3.19% to 80.51% for two residents. In Delta town 9211, resident 4 repaid
a debt the next day. Delaying the shift changed that repayment to another
shift. In 9215, resident 26 took no turn the next day in either branch.
A later ledger replay showed two debts at the first cutoff and none at
the second.

## One question per town

Each method picks someone who acted today and an action absent from
their last three days. The [host](host.boy) copies the agenda before
today's turns and delays only that person's intent by one day. Others
can still approach them. A hit requires the chosen action tomorrow in
the ordinary branch alone. This tests a whole turn and its repercussions
over one day. It cannot establish lasting benefit.

[The native chooser](notice.boy) sees only anonymous action symbols and
gaps. It learns counts from 9,000 four-day windows in five ordinary towns.
For recent symbols `a b x`, estimate **p** for tomorrow's **y** from
`a b * y` windows, pooling all endings for unseen pairs. If **h** of **n**
windows beginning `a b x` end in **y**, use **q = (h + 8p)/(n + 8)**.
The experimenter supplied the vocabulary, estimator, rankings, delay
and score. Goodboy selects the resident and target. Python checks every
choice and scores the replays.

| Hits | Ordinary | Shifted | Stress | Total |
| --- | ---: | ---: | ---: | ---: |
| Largest rise (lift), q − p | 15 | 3 | 10 | 28 |
| Uniform question | 3 | 0 | 1 | 4 |
| Uniform resident, then best rise | 3 | 1 | 2 | 6 |
| Rarest pair b x, then best rise | 6 | 6 | 8 | 20 |
| Largest q | 17 | 8 | 14 | 39 |
| Rise after shuffling days within lives | 0 | 1 | 1 | 2 |

Each condition has 18 towns, one cutoff per town on days 18–35 and one
draw per random baseline. Shifted moves ovens and disables credit. Stress
moves ovens, keeps credit, disables retries and schedules a field closure
on days 25–31. Across 6,733 eligible questions, largest q won all 11 cases
where its hit score differed from rise. Only 6 of 26 rise choices with
p below 10% hit.

**Exploratory follow-up.** Rise asked about repayment in 8 shifted towns.
We then ran 12 new seeds with credit on and off. With credit off, fitting
through yesterday on local lives eliminated all seven repayment questions
but tied the original at 2 hits. An equally short ordinary sample also
eliminated them and scored 1. Local largest q scored 6.

## Reproduce offline

From the repository root with the compiler built, run the two-town smoke
or the full comparison. Add `--show questions` or `--show lives` to the
full command for detailed TSV output.

```sh
python3 -B tests/world/attention/check.py
python3 -B tests/world/attention/check.py --full
```

The full run checks both sets of choices against the [original seals](seals.tsv)
before simulating held-out futures, then reconstructs [scores](summary.tsv)
and four ledger histories. Historical filenames and hashes are local records
without an external timestamp. Paired wins use rise as reference in the
trial and local rise in the follow-up. Extensions charge each method for
both branches, excluding training, shared history and verification.
