// An exact symbolic summary over the u32 ring. base == 0 is unknown,
// base == -1 is a constant, and a positive base is a local's unique id.
// A summary is also proof that the entire expression is effect-free.
// Never simplify opaque terms, even when multiplied by zero.
typedef struct { int base; uint32_t a,b,shift; } Affine;

static Affine literal_form(uint32_t value) { return (Affine){-1,0,value,0}; }
static Affine variable_form(int id) { return (Affine){id,1,0,0}; }
static Affine combine_form(char op,Affine x,Affine y) {
    if (!x.base || !y.base || x.shift || y.shift) return (Affine){0};
    if (x.base>0 && y.base>0 && x.base!=y.base) return (Affine){0};
    int base=x.base>0?x.base:y.base;
    if (op=='+') return (Affine){base,x.a+y.a,x.b+y.b,0};
    if (op=='-') return (Affine){base,x.a-y.a,x.b-y.b,0};
    if (op=='*' && (!x.a || !y.a))
        return (Affine){base,x.a*y.b+y.a*x.b,x.b*y.b,0};
    return (Affine){0};
}
typedef struct {
    int statements, target;
    Affine update;
} Producer;
static Producer step;

static int can_advance(Affine output) {
    return step.statements==1 && step.target>0 &&
        (step.update.base==step.target || step.update.base==-1) &&
        !step.update.shift && output.base==step.target &&
        output.a==1 && output.b==0 && output.shift<32;
}
