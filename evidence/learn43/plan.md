# Evaluation after task 100

Independent authors G and H supply application and composition tasks respectively. The known task 101 is excluded from the new score. Freeze both task banks before judgment. Each author supplies two groups. Use the first only for selection and diagnosis. Open the second after fixing the final mechanism, ablations and selection rule.

## Task selection

In author order take the first 24 valid distinct applications and 96 distinct compositions per group. Report smaller counts if the supply runs short. Report the first valid application in each group as the actual next task. Use complete output vectors on [−28,28]² to remove functions matching the 100 lessons, development tasks, the same group or earlier groups. Expose 12 input/answer pairs to the solver. Only the evaluator receives the remaining 3,237 points. Verify all 3,249 points on the square. Report wrong answers, abstentions and paired gains and losses separately. A pass applies only to this finite domain.

## Training and controls

Freeze the same code before training on 100 sequential lessons from scratch. Each lesson exposes 12 rows, the learner's own proposal and one bit of verification feedback. Only a verified pass supplies a positive example. Evaluation never writes back. Take snapshots after 0, 10, 50 and 100 tasks. Limit each test to 16,000 attempts and count construction, scoring and retrieval according to the interface.

Compare the same strategy with and without experience. Other controls include the original empty library, earlier `grow` and whole-task caching. Report actual resources because searchers can have different costs per operation. Check task order and restarts for both fresh-process and batched execution. Compare against compiled Goodboy results. Exclude validation from search time. Seeds are used for task generation only. The learner sees no task IDs. G and H use seeds 24398711 and 78176039, adding 530931 to each for the second group. Use the course coordinate generator for initial samples, with seeds 708181 and 490531 for groups one and two respectively, plus the task index. The course and development data use public practice tasks. Development and scoring run locally.

## Selection

Six independent implementations share an interface without a prescribed knowledge representation. Rank first by correct count and then by fewer wrong answers, also checking gains over the same method with empty memory. Exclude excess-budget runs and intentionally weakened cold starts. Development failures can motivate revisions. A separate implementation targets toolchain integration. Record the final candidate before opening group two. Base the primary result on the selected implementation compared with its empty state on identical tasks. Retain that selection even if another method later scores higher. Test unrelated experience, removal and order perturbations separately. Tasks from the same generator or author may be correlated. Coverage is limited to integer functions within the specified grammar.
