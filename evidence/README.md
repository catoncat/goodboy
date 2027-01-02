# Experiment archive

Each study records a question, a method, the inputs and the evidence for its conclusions. Start with the [research guide](../RESEARCH.md) for build commands or the [language reference](../LANGUAGE.md) for the behavior of a Goodboy program.

For historical studies that use the removed `job` entry point, run their scripts from the [matching source tree](https://github.com/catoncat/goodboy/tree/07f006a5ec3f178271ab9cd0db7403ac6302aa25). Use the exact toolchain named in each report for published measurements.

| Question | What to inspect |
| --- | --- |
| Which search can replace a definition? | [Candidate programs, counterexamples and verification](find43/README.md) |
| What information does the future require? | [State minimization and recurrence certificates](memory/README.md) |
| Does a planner know enough to act? | [Plans under incomplete information](dual43/README.md) and [a two-day simulation](quay43/README.md) |
| Does experience transfer to a new task? | [Program synthesis](native43/README.md), [planning](practice43/README.md) and [relay networks](experience43/README.md) |
| Can a learner detect a misleading assumption? | [Equivalent circuits](invariant43/README.md) and [edits that preserve action choices](refine43/README.md) |
| How sensitive are performance results to inputs and hardware? | [Sorting](order-learning.md), [locality](locality-order.md) and [early measurements](RESULTS.md) |

## Reading a result

An exhaustive check concerns a specified finite domain. A certificate can cover arbitrary input lengths under the stated model of computation. Success on a held-out sample estimates performance on that sample. Check the comparison program, per-task budget and treatment of timeouts before comparing counts.

A smaller search tree can take longer to traverse. Where available, the reports separate the number of states expanded, the cost of evaluating a candidate and the elapsed time for the whole program. Timings refer to the recorded hardware and build.

## File provenance

The [checksum table](documentation.tsv) maps changes to files referenced by experiment manifests. Its columns give the path and SHA-256 digests before and after publication of the English reports. The table includes edited protocols, public task descriptions, metadata, replay helpers and affected checksum lists. The edited descriptions summarize the tasks. Use the original files for a byte-for-byte comparison of the study inputs.

In the updated checksum lists, only entries for the edited files and enclosing lists change. Compiler and solver digests still refer to the versions used in each study. For example, the [first compiler study](find43/freeze.sha256) names an earlier front end, so checking that entire list against the current compiler will report differences. The original manifests for the [state experiments](memory/README.md#reproduction) remain intact because their digests contribute to the random seeds. The published table records provenance without implying a new run.

Compare the original and published protocol in a full clone, from the repository root.

```sh
revision=379a6ac1a14ce31a1151812affc41975b1de5af6
path=evidence/memory/protocol.md
git show "$revision:$path" | shasum -a 256
shasum -a 256 "$path"
grep -F "$path" evidence/documentation.tsv
```

For the complete earlier tree, use [the archived revision](https://github.com/catoncat/goodboy/tree/379a6ac1a14ce31a1151812affc41975b1de5af6). Some experiments also require a separate historical binary or dataset. Each report lists the available reproduction steps and their scope.
