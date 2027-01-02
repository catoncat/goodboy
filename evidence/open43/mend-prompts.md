# Testing the revised policies

Generators L and M implement the same [input and output contract](prompts.md#test-design) as the first instrument set. Each produces four families of 24 distinct deterministic instruments. At least 60 per generator depend on five to eight switches. Policies must predict all 256 readings after 24, 48 and 96 probes without knowing the dependency count.

L tests transfer to new mathematical structures. M tests a policy's response to misleading evidence. It includes instruments that agree with a plausible rule over many inputs before diverging, with a mix of local and nonlocal exceptions. The two results are reported separately. Both generators were developed independently of the revised solver.
