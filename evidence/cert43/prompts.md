# Identification problem and test construction

An instrument maps eight binary switches to a reading in 0..3. Only four or fewer switches affect the result. A solver knows this bound but has no information about which inputs matter or how the machine combines them.

## Policies AA and AB

Each policy chooses at most 24 distinct settings in 0..255. The objective is to leave exactly one complete response table consistent with the observations and the dependency bound. An independent evaluator checks uniqueness, so the policy only chooses measurements. It receives neither a device ID nor the answer.

The single-file Python interface is `probe(ask)`. Calling `ask(x)` returns an integer. The evaluator ignores the return value of `probe`. Policies are deterministic and start fresh on each instrument. No file, environment or callback inspection is allowed. Offline precomputation is permitted. Targets were under one second for import, 45 ms average CPU time per device and 100 MB of memory. Development used a single thread with a budget of 35 CPU seconds and less than 4 MB of disk space per policy.

## Independent set AC

The generator exports `tasks() -> list[tuple[str, bytes]]`. Each entry pairs a short ASCII family name with a 256-byte response table. There are three families of 48 distinct instruments each, with one to four relevant switches. The generator checks for duplicate tables and violations of the dependency bound. The design includes different levels of difficulty within a family. Its development budget was 8 CPU seconds, 80 MB of memory and 2 MB of disk space. The generator has no access to the policies.

The policy and generator use the Python standard library. Their checksums were recorded independently before comparison.
