# Identifying an instrument from its readings

An instrument has eight switches and four possible readings. Repeating a setting always produces the same reading. How many measurements does it take to predict the response to every setting? These two programs use ordinary [Goodboy functions and I/O](../LANGUAGE.md#input-output-and-data-processing). Run the commands from the repository root.

| Program | Assumption | Result |
| --- | --- | --- |
| [instrument.boy](instrument.boy) | At most four switches matter | A conditional proof of a unique function, an unresolved ambiguity or a contradiction |
| [inquire.boy](inquire.boy) | Any of the eight switches may matter | A provisional table, with an option to check all 256 settings |

## At most four relevant switches

The program assumes at most four switches affect the reading. It has to discover which ones. Send `?` on its own line. For each decimal setting from 0 through 255, reply with the corresponding reading on one line. The lowest bit represents the first switch. A line beginning with an equals sign ends the round after at most 24 measurements. Send `?` again for another round or close standard input.

- `= 165 2233001100112233` means exactly one function is consistent with all measurements under the assumptions. Compute the bitwise AND of the input and 165. Locate the result among the 16 submasks of 165 in ascending integer order and read the digit at that position. For example, input 164 gives 3. The mask contains enough switches to express the result and may include irrelevant ones.
- `= ?` means the measurement budget ran out with several different functions still consistent with the readings.
- `= !` means no function satisfies the assumptions. Agreement on a finite sample cannot establish that the device itself meets the assumptions. A hidden influence from a fifth switch can invalidate a conditional conclusion.

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

The last query in the example is 164. The program then prints `= 165 2233001100112233`.

## Without a dependency bound

Here any combination of switches may affect the result. The program starts afresh on each device and can revise its predictions as new readings arrive.

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire
```

Send a line containing `?`. For each decimal integer from 0 through 255, set the switches according to its bits, with the lowest bit representing the first switch. Reply with `0`, `1`, `2` or `3` on its own line. After readings 24, 48 and 96, the program emits a line of the form `= flag table details`. These reports require no response. Only a line containing a single `.` ends the round. Then close the input or send `?` again.

- The prediction table contains 256 digits in order of setting from 0 through 255. A flag of `1` provisionally accepts the table, and `0` withholds judgment. Either choice can be wrong.
- `project=m` looks up a reading using switch mask m. `xor=d/e` conjectures that applying XOR d to the setting applies XOR e to the reading. `edit=p~q` conjectures that replacing the bits on which p and q differ from their values in p to their values in q preserves the reading for every assignment of the other bits. Multiple rules are comma-separated. Only the first five local substitutions are shown. `rules` counts accepted local substitutions and `free` counts the groups of settings induced by these transformations.
- `min` gives the smallest number of switches that can explain every observed reading. `gap` is the fewest bits needed to specify a partial setting that has never occurred. For example, `gap=6 hide=63/3` means no measured setting satisfies `(x & 63) == 3`. Changing only the readings at these settings preserves agreement with all observations.
- `holes` counts unknown entries before completion from nearby samples. `age` counts how many steps the entire table has stayed unchanged at checks every four steps. `drop` and `last` report the number of internal rule failures and the latest failure. They may reflect temporary guesses made between reports.
- `break=49/64/1/2` means reading 49 first refuted the preceding public prediction table. At setting 64 it predicted 1 but observed 2. `break=-` means no such counterexample has appeared yet.
- With `build/inquire verify`, continue answering the remaining 160 questions after the report at reading 96. In the final `= verified table min=… break=…` report, the minimum number of switches is the device's actual dependency count. Without additional assumptions, the program cannot certify the complete table while any setting remains unmeasured.
