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
// Only scopes entered *after* a proven fresh, immutable receiver's birth
// must keep its backing allocation. Unproven receivers protect every scope.
static void retained_by(Effect *born) {
    for (Effect *e=effect;e && e!=born;e=e->outer) e->escapes=1;
}
static void retaining_write(void) { retained_by(NULL); }
static int retains(int type) { return type>=TY_STR; }

// Record dependencies while checking actual calls (including methods). A cycle
// with no allocation source needs no arena work. Only a previously unresolved
// call inside a loop can require revisiting that caller's generated code.
typedef struct Use {
    Decl *caller;
    int loop;
    struct Use *next;
} Use;
static Use *uses[GB_DECLS];
static int resolved;
static void call_effect(Decl *d) {
    if (d->allocates) temporary_storage();
    else if (!resolved) {
        Use **head=&uses[d->id-1], *link=take(sizeof *link);
        *link=(Use){active,effect->outer!=NULL,*head};
        *head=link;
    }
}
static void resolve_effects(void) {
    Decl *queue[GB_DECLS];
    int tail=0;
    for (int i=0;i<ndecl;++i)
        if (declarations[i].allocates) queue[tail++]=&declarations[i];
    for (int i=0;i<tail;++i) {
        for (Use *u=uses[queue[i]->id-1];u;u=u->next) {
            Decl *d=u->caller;
            if (u->loop) d->replay=1;
            if (!d->allocates) { d->allocates=1; queue[tail++]=d; }
        }
    }
    resolved=1;
}
