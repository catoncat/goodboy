# Independent replication

The replication uses the same [instrument and generator contract](prompts.md#test-design) with fresh generators I, J and K. Each generator supplies 96 distinct tables across four families, with 24 tables per family. At least 60 tables per generator use five to eight switches. The policies have no information about the number of relevant switches.

I and J form the regular replication set. K is a separate stress set. Its instruments make a simple hypothesis plausible until an informative setting exposes an exception. The test includes nonlocal dependencies, several difficulty levels and exceptions affecting more than one entry. The generators did not receive source code for the policies.
