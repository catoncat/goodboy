# Prediction under an unknown dependency structure

An instrument is a deterministic function from settings 0..255 to readings 0..3. It can depend on any subset of eight switches. Each trial starts without observations from earlier trials.

## Prediction protocol

The six candidate policies A–F choose 96 distinct settings. At measurements 24, 48 and 96, each policy reports a table of all 256 predictions, a decision to use it or abstain, and a short account of its current hypothesis. Each prediction must agree with all measurements so far. Reports receive no feedback. A policy may revise its hypothesis or choose new experiments between checkpoints.

The evaluation reports exact tables, accuracy on unseen settings and the cost of acting on a wrong table. Accepting an exact table scores +1. Accepting a table with at least one error scores −4. Abstention scores zero.

Each implementation exports `learn(ask, emit)` from a single Python 3.11 module and uses the standard library. `ask(x)` takes and returns integers. `emit(table, use, note)` takes 256 bytes, a Boolean and at most 180 characters. No clock, file, network, environment or callback inspection is available to the policy. The targets were import under one second, less than 35 ms average CPU per instrument and under 100 MB of memory. The per-policy development budget was about 30 CPU seconds and 4 MB of disk space.

## Test design

The independent generators G and H each supply four families of 24 instruments. Families vary in mathematical structure and difficulty. At least 60 instruments in each set genuinely depend on five to eight switches. A smaller number use fewer switches as controls. Whole tables are deduplicated. A mix of learnable regularities and counterexamples tests whether a policy abandons a plausible but incorrect model.

Each generator uses Python 3.11 and exports `tasks() -> list[tuple[str, bytes]]`. Each pair contains an ASCII family label and a 256-byte table with values in 0..3. The generator budget was 10 CPU seconds, 80 MB of memory and 2 MB of disk. Each policy and generator was developed in its own directory and frozen before comparison.
