# Two participants, one bit each

A and B privately observe one input each. A sends a bit. B observes
that bit, replies with a bit and chooses a local action. A observes
the reply and chooses a local action. Neither sees the other input.
The program learns the two conventions jointly before either acts.

## A new task

Use unsigned decimal integers and zero-based indices. Provide one file
per task, with one record on each line and a newline at the end.

1. `n m a b` gives counts of A's inputs, B's inputs, A's actions and
   B's actions. Each input count is 1 to 32. Each action count is 1 to 16.
2. Supply n nonzero legal action masks on one line, one for each A input.
   Bit k allows action k. For example, 5 permits actions 0 and 2.
3. Supply m masks for B, using the same convention.
4. Each remaining line sets `i j x y value`. A sees i and chooses x.
   B sees j and chooses y. The pair earns value, between 0 and 1000000.
   Omitted payoffs are zero. Use at most one line per tuple.

The objective is the sum over all input pairs. Weights can encode a
distribution. The two parties share the rules, including the reward
function, before a trial. Only the bit messages cross during a trial.

```sh
make -s kit
build/goodboy release build/signals examples/signals.boy
build/signals < task.txt
build/signals 2000000 sender < task.txt > build/a.boy
build/signals 2000000 receiver < task.txt > build/b.boy
build/goodboy release build/a build/a.boy
build/goodboy release build/b build/b.boy
```

The first row is `# earned independent-ceiling exact trials`. The ceiling
allows both parties to see both inputs. Exact is 1 after a proof and
0 if the search budget ran out. The budget counts sender extensions,
defaults to 2000000 and must cover at least n extensions. Each A row
lists input, first bit and the actions for replies 0 and 1. Each B row
lists input followed by two (reply, action) pairs, one per first bit.

Run `build/a i` to get the first bit. Run `build/b j first-bit` to get
the reply and B's action on separate lines. Run `build/a i reply` to get
A's action. Use the same task and budget when generating both programs.
Neither executable reads a task file, the other program or any live state.

## Search

The [library](../../../stdlib/dialogue.boy) assigns sender inputs one at a
time. For each assigned input, it tries a message and two legal actions,
one per reply. Given these choices, every receiver input and incoming
bit can already optimize its response independently. Record the shortfall
from the best legal payoff at each input pair. All future shortfalls are
nonnegative, so the sum of current minima is a lower bound on lost reward.
A branch cannot beat a complete incumbent once this bound reaches the
incumbent's loss. The first bit may be renamed globally. Reply bits may
be renamed independently on each side of that split. These symmetries
remove redundant paths. Worst-case search is exponential.

## Reproduce the meeting examples

```sh
build/signals < tests/world/dialogue/three.in
build/signals < tests/world/dialogue/four.in
python3 -B tests/world/dialogue/check.py build/goodboy
```

Input i means slot i is busy. Each feasible meeting earns one point. The
generated policies meet in 8 of 9 cases on three slots and all 16 cases
on four. For the latter, A's first bit partitions busy slots into {0, 3}
and {1, 2}. The two other slots are guaranteed free for A. B picks an
available one of those two and tells A which. On three slots the same
construction can leave only one option, which might be busy for B.

The [independent check](judge.py) enumerates B's possible behavior for
one message. At each A input, the best response to each return bit is a
most frequent legal slot. Pair two such score vectors and take their
coordinate-wise maximum to allow A to choose which message to send.
This covers every deterministic protocol. The maxima match the compiled
programs, including the unavoidable miss on three slots. There is also a short obstruction. Two sender inputs
must share a message. Let B be busy at the remaining slot. Whichever
of the other two slots B picks is closed to one of those senders.
The runner also
checks all local outputs of the separate executables and 30 generated
games with asymmetric rewards and legal actions.
