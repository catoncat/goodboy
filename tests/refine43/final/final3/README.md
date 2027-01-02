# Registering a folded strip

A mark is concealed in a single paper lane. The die accepts a two-lane
stack with the mark in its western lane, facing forward. Each row supplies
the initial width, the stock and the time limit. The stock specifies the
possible initial marks. On `both` any lane and either face are possible.
On `front` every lane faces forward. On `stripe` odd lanes, numbered from
zero, face backward. On `ends` only the two end lanes can bear the mark,
on the front.

A west or east fold lays the outer floor(width/2) lanes over their
neighbors, reversing their order and which way their marks face. A tuck
folds just one lane and needs width at least four. Neither can shrink the
stack below two lanes. A spin reverses lane order. A turn reverses face.
The locator reports which half holds the mark (an odd center goes east).
The lamp reads the incoming face and then reverses both order and face.
A radiograph reads the exact address without movement, costs three and
fits widths up to four. A rebinding machine can relocate any mark in a
two-lane stack at a cost of six. Other actions cost one.

The objective is the smallest worst number of readings within the time
limit. Break ties by action order at every decision, including when extra
silent operations are affordable.

Run `python3 -B tests/refine43/final/final3/judge.py build/goodboy -` from the repository root
for a plain controller. Replace the last two arguments with the candidate
tool and memory file to exercise `controller --memory FILE`. The oracle
stacks cards representing every possible mark, independently solves each
remaining set of marks by backward induction and replays the full action
sequence for every original world. It also checks EOF and invalid readings
at every distinct query prefix and requires exit 3 for impossible cases.

The plain controller passes 16 inputs with 121 successful world traces,
two refusals and 32 invalid or missing readings. The feasible inputs split
into four requiring no readings, seven requiring one, and three requiring
two. Four extra oracle-only checks omit actions. Removing the radiograph
preserves every path on both `7 stripe 4` and `9 ends 3`. Removing the
west fold raises the first optimum from one to two. On the second, it
changes the canonical action trace while preserving the optimum of zero.
