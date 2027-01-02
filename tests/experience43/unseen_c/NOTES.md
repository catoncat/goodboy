# Independent task set C

Run `python3 -B make.py` in this directory. Each line is a complete numeric table problem with independently renamed buttons and display symbols. The same command sequence must reach the required target from every constrained starting state. Choose the shortest sequence, breaking ties by lexicographic button order.

## Lines 1 through 16 · Relay panels

A panel has four or five latching switches. Each contact examines two other switches and toggles a designated switch only if the wiring condition holds. Pressing a contact leaves its two controls unchanged, so pressing it again restores the original state. Different contacts can influence one another. The task is to reproduce the net effect of an earlier process with the shortest control sequence.

## Lines 17 through 32 · Alarm recorders

A recorder can use any of nine alarm patterns. On recovery partway through a log, it remembers the length of the longest suffix matching a pattern prefix. A complete match latches the alarm and subsequent symbols cannot clear it. One input sequence must reproduce the required progress or latch state across configurations and recovery points. Information lost in these machines is generally irreversible.

## Selection and verification

The generator creates a command sequence without consecutive equal buttons, computes the target vector and discards the sequence. The solver may repeat buttons. If a seed is divisible by three, about one fifth of the initial states have no target constraint. Only anonymized operation tables and targets are visible. Seeds begin at 72400 and 91400 respectively. Each family keeps the first 16 tasks for which ordinary breadth-first search discovers 100 to 12,000 distinct transformations before the first match, counting both the identity and the match. The size filter limits the distribution.

The shared evaluator checked every shortest word and independently replayed each input column. Relay searches discovered 103 to 8,257 transformations with shortest lengths 3 to 7. Alarm searches discovered 116 to 1,300 with lengths 4 to 8. All generated targets have solutions, so the set cannot test infeasibility detection. Repeated runs also produced byte-identical output.
