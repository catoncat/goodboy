// A checked program has no pointers, globals or closures. A produced string
// or array can outlive a loop iteration only by being returned, assigned to
// retaining storage, or passed through writable aggregate arguments. Return
// bypasses the rewind. Reject the optimization for the other two cases.
typedef struct Effect {
    struct Effect *outer;
    int allocates, escapes;
} Effect;
static Effect *effect;
static void temporary_storage(void) {
    for (Effect *e=effect;e;e=e->outer) e->allocates=1;
}
static void retaining_write(void) {
    for (Effect *e=effect;e;e=e->outer) e->escapes=1;
}
static int retains(int type) { return type>=TY_STR; }
