# Three rounds of search policy evaluation

Five independent implementations used the same [environment and resource limits](environment.md).

1. **Search quality.** Design a program search policy that can guide a search on unfamiliar tasks. Compare it with the recognition baseline. The policy may use execution feedback and revise its representation or search process. It must run independently, without neural networks, gradient descent or external services. Development uses separate tasks from evaluation.
2. **Simplification.** Preserve the strongest first-round implementation. Test which parts can be removed and whether a different representation improves size, speed or generalization. Count task-specific data, constants and runtime dependencies. Compare both versions on new problems.
3. **Compiler transfer.** Apply the policy to previously unseen programs from independent authors. Use failures to revise its assumptions, then evaluate the revision on a second set of unseen programs.

The evaluation retains the original measurements and checks answers independently.
