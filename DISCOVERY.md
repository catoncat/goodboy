# What can a compiler discover?

Goodboy aims to let programmers describe a computation simply and use implementations they might never have thought to write. A derived implementation must run on an ordinary computer with no dependency on the system that proposed it.

**Preserve the programmer’s intent. Keep what the machine learns.** During development, a model can change the representation, the observations and the search procedure itself. A useful result includes an executable implementation, the conditions under which it works, evidence and counterexamples. If a deterministic rule still works after we remove the search that found it, we keep the rule. Future experiments can challenge it with new problems.

The [experiment index](RESEARCH.md) lists reproduction commands, toolchain versions and historical benchmarks. The [language reference](LANGUAGE.md) specifies which features are available to ordinary programs.

## Experiments you can replay

In the [compiler experiments](evidence/find43/README.md), a settlement program refutes a direct formula. A second counterexample shows that binary search can skip the correct answer. The compiler infers a step size from the residuals and checks every point in the declared domain to prove that the search still finds the earliest date. A separate pass infers what to remember from ordinary three- and four-level loops. When counting by category exceeds the budget, it tries weighted combinations of a smaller set of quantities. Both paths can run offline on new source programs.

The [native experiments](evidence/native43/README.md) explore two kinds of evidence. Given a full batch definition, the compiler can prove some incremental implementations equivalent. Given only readings and available operations, it can change its probes, propose hidden state in response to counterexamples and submit the result to an independent judge. The second setting limits what the observations can prove. The report also lists tasks lost after learning, compares short search policies with a recognition network on the same tasks and records independent attempts to redesign the search procedure.

## Seven design principles

1. **Start with intent.** Authors specify results and the ordering, side effects and numerical behavior that must survive a transformation. The compiler explores implementations.
2. **Leave complexity to the machine.** Keep source programs simple. Unconventional implementations are welcome when they can be checked, maintained and shown to benefit users.
3. **Revisit assumptions.** Test constraints against mathematical properties, the cost of the hardware operations and the computation itself. Goodboy’s own past decisions are open to revision.
4. **Explore beyond intuition.** Give models room to invent algorithms. State when each transformation preserves behavior and keep evidence that others can check.
5. **Make discoveries last.** Put successful methods into the compiler, standard library, verification tools and reproducible experiments. The shipped toolchain and generated programs should work without a model, subscription or cloud service.
6. **Let the language evolve.** Use failures to reconsider what the compiler observes, which algorithms it can choose and which abstractions the language offers.
7. **Test against real applications.** CompilerBench was the first test. Web services, databases, graphical interfaces, games, scientific computing and the compiler itself should exercise different parts of the design.

## Parallel research directions

| Area | Goal | Reproducible starting point |
|---|---|---|
| Performance | Improve benchmark results and pursue microsecond execution times. Measure end-to-end latency, the edit–build–run cycle, memory and code size. | [Three-way comparison for 0.4.2](evidence/v42/README.md) |
| Language | Extend the general-purpose language and explore generics, concurrency, self-hosting, web applications and graphical interfaces. | [Current syntax and limits](LANGUAGE.md) |
| Discovery | Use counterexamples to develop new algorithms, strategies, representations and abstractions. Preserve results that ordinary programs can use offline. | [Scheduler for eight packaging lines](tests/dispatch42.boy) and [comparison tool](tools/dispatch42.py) |

## How we run an experiment

Could another representation eliminate work? Does the result transfer to an independently written program? What could the tools still do if the model disappeared today?

1. Run a small program end to end. Compare every observable behavior with a slow equivalent implementation or an independent reference. Include failures, empty inputs, aliases and evaluation order.
2. Find two inputs the current policy treats alike that favor opposite choices. Propose competing explanations and run the cheapest test that separates them. After two rounds of parameter tuning, revisit the assumptions shared by both versions.
3. Change one aspect of the policy at a time, including its observations, representation or available transformations. Use ordinary programs to replay counterexamples and collect timings. Exclude shortcuts keyed to task names, seeds or fixed sizes.
4. Alternate the baseline and candidate. Charge for decisions, allocation, conversion and fallback. After a breakthrough, remove older rules one at a time. Record any limit on where the benefit holds.
5. Freeze the candidate before testing on unfamiliar programs and distributions. Record assumptions, counterexamples, failures, reasons for falling back and reproduction commands. Make clear which features ship and which are prototypes.

The method draws on [Beating Neural Nets](https://trinkle23897.github.io/beating-neural-nets/) and the author’s [guide to exploring policies](https://trinkle23897.github.io/beating-neural-nets/prompts/imagenet/6.3/revised/explore-policy/SKILL.md).

## What the experiments produced

- [From paper to kernel](evidence/v42/magellan.md) applies the experimental controls in [Magellan](https://arxiv.org/pdf/2601.21096) to separate the choice of a policy, the proof that a transformation is legal and the code it produces.
- [Counterexamples and generated sorting operations](evidence/v42/discovery.md) preserves the original instructions, writable bit arrays and dynamically generated sorting steps. The [streaming experiment](evidence/v42/live.md) checks when a change of strategy can reuse a histogram.
- The [offline synthesizer](evidence/v42/offline.md) accepts new Goodboy cost functions, generates alternative programs, checks them and measures their running times. The fourth held-out problem led to a simpler direct construction.
- The [language prototype](evidence/v42/intent.md) lets authors specify finite records, ordering constraints and when to emit results. The compiler determines which programs are legal candidates.
- [What the future can distinguish](evidence/v42/future.md) uses permitted operations and observations to determine when the program can forget information. It can exhibit a pair of histories that a later rule change makes impossible to distinguish from the retained state.
- [Deriving memory from future differences](evidence/memory/README.md) documents a reversible integer transformation, tests that distinguish alternatives on separate branches and a six-cell recurrence. It includes blind tests and failures across several mathematical domains. Run [goodboy-solve](tools/goodboy-solve) to try the same procedure on a new local specification.

These tools belong to the research distribution. The released compiler and competition entry run independently of them.

## The 101st problem

The [cross-task learning study](evidence/learn43/README.md) tests three ways of retaining experience. One records which structures were worth trying first. Another verifies whether two computations in a search duplicate each other and records the step it can skip. The third synthesizes a ranking program from anonymous choices alone. Each experiment reports solutions lost after learning, the effect of removing the learned information and the costs. The Goodboy toolchain runs the new commands locally. The program that interprets anonymous choices remains a separate experiment.

## Which discoveries survive a change of setting?

In [unfamiliar worlds](evidence/outer43/README.md), the coordinates and actions available to the solver become hypotheses to test. In [learning across generations](evidence/culture43/README.md), a learner sees fragments of its predecessor’s behavior without receiving its code. Full observation helped. Fragments provided little benefit, and the evidence does not establish a compositional language.

A correct prediction can still be a lucky guess. Once an independent judge confirms the answer on every input, ask whether the observations also rule out every other legal world with a different answer. The [identifiability study](evidence/cert43/README.md) uncovered ambiguities hidden by the original scoring rule. Its test now drives a [Goodboy program that selects the next measurement](examples/instrument.boy). The proof depends on a small set of assumptions. Test inputs that violate them separately.

After [removing the four-switch limit](evidence/open43/README.md), the [measurement program](examples/inquire.boy) tracks two quantities. Observed readings imply a lower bound on the number of relevant switches. Unobserved settings determine how simple a hidden exception could still be. Independent algorithms can check both bounds. The full function remains a hypothesis, so the program uses any remaining measurement budget to look for a reading that could refute it.
