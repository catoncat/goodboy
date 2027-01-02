/* Reuse the snapshot frontend's real Decl, code buffer and gen. */
#define main gpc_frontend_main
#include "frontend.c"
#undef main
#include "contract.h"
#include "gp_check.h"
#include <assert.h>

enum { rows = 128 };
static uint32_t inputs[rows][4] = {
    {0,0,0,0}, {1,1,1,1}, {UINT32_MAX,2,3,4}, {0,UINT32_MAX,7,8},
    {0x80000000u,0x7fffffffu,0,UINT32_MAX}, {UINT32_MAX,UINT32_MAX,0,1}
};
static int cases;

static void emit_case(const GbGuess *g, int cost) {
    Field fields[] = {{.id=71}, {.id=8}, {.id=313}, {.id=29}};
    Decl d = {.nargs=4, .fields=fields};
    assert(gp_validate(g, 4) && gp_cost(g) == cost);
    program.n = 0;
    gp_emit(g, &d);
    printf("static U f%d(U v71,U v8,U v313,U v29,int use){if(use){\n%s"
           "}return v71^v8^v313^v29;}\n", cases, program.s);
    printf("static const U y%d[]={", cases++);
    for (int i=0; i<rows; ++i) printf("%luu,", (unsigned long)gp_eval(g, inputs[i]));
    puts("};");
}

static void invalid(void) {
    GbGuess g = {0};
    assert(!gp_validate(NULL,1) && !gp_validate(&g,1));
    g.n = -1; assert(!gp_validate(&g,1));
    g.n = 161; assert(!gp_validate(&g,1));
    g.n = 0; gp_arg(&g,1);
    assert(!gp_validate(&g,0) && !gp_validate(&g,5));
    assert(!gp_validate(&g,1) && gp_validate(&g,2));
    g.node[0].imm = UINT32_MAX; assert(!gp_validate(&g,4));
    g.node[0].imm = 0;
    gp_lit(&g,0); gp_op(&g,GP_IF,0,1,1);
    GbNode *p = &g.node[2];
    p->a=-1; assert(!gp_validate(&g,1));
    p->a=2; assert(!gp_validate(&g,1));
    p->a=0; p->b=INT_MAX; assert(!gp_validate(&g,1));
    p->b=1; p->c=-1; assert(!gp_validate(&g,1));
    p->c=3; gp_lit(&g,9); assert(!gp_validate(&g,1)); /* dead forward edge */
    p->op=-1; assert(!gp_validate(&g,1));
    p->op=GP_IF+1; assert(!gp_validate(&g,1));
    for (int op=GP_SHL; op<=GP_DIV; ++op) {
        p->op=op; p->b=0; assert(!gp_validate(&g,1));
        p->b=1; g.node[1].imm = op<=GP_SHR ? 32 : 0;
        assert(!gp_validate(&g,1));
        g.node[1].imm = op<=GP_SHR ? 31 : UINT32_MAX;
        assert(gp_validate(&g,1));
    }
}

int main(void) {
    invalid();
    uint32_t seed=389;
    puts("#include <stdio.h>\n#include <stdint.h>\ntypedef uint32_t U;\n"
         "static const U x[][4]={");
    for (int i=0; i<rows; ++i) {
        putchar('{');
        for (int j=0; j<4; ++j) {
            if (i>=6) inputs[i][j] = seed = seed*1664525u+1013904223u;
            printf("%luu,", (unsigned long)inputs[i][j]);
        }
        puts("},");
    }
    puts("};");
    GbGuess g={0};
    gp_lit(&g,UINT32_MAX); emit_case(&g,1);
    g.n=0;
    for (int j=0; j<4; ++j) { gp_arg(&g,j); emit_case(&g,1); }
    /* Independent answers for UINT32_MAX with 2, shift 31 or divisor 3. */
    static const uint32_t expected[] = {
        [GP_ADD]=1, [GP_SUB]=0xfffffffdu, [GP_MUL]=0xfffffffeu,
        [GP_AND]=2, [GP_OR]=UINT32_MAX, [GP_XOR]=0xfffffffdu,
        [GP_SHL]=0x80000000u, [GP_SHR]=1, [GP_MOD]=0, [GP_DIV]=0x55555555u,
        [GP_EQ]=0, [GP_LT]=0
    };
    for (int op=GP_ADD; op<=GP_LT; ++op) {
        g.n=4;
        int b = 1;
        if (op==GP_SHL || op==GP_SHR) b=gp_lit(&g,31);
        if (op==GP_MOD || op==GP_DIV) b=gp_lit(&g,3);
        gp_op(&g,op,0,b,INT_MIN);
        emit_case(&g,3);
        assert(gp_eval(&g,inputs[2])==expected[op]);
        if (b==4) {
            g.node[b].imm=op<=GP_SHR ? 0 : UINT32_MAX;
            emit_case(&g,3);
        }
        if (op==GP_EQ || op==GP_LT) {
            g.node[4].b=0; emit_case(&g,2);
        }
    }
    g.n=4; gp_op(&g,GP_IF,0,2,3); emit_case(&g,4);
    assert(gp_eval(&g,inputs[2])==3 && gp_eval(&g,inputs[3])==8);
    g.n=4; gp_op(&g,GP_MUL,0,1,0); gp_op(&g,GP_ADD,4,4,0);
    assert(gp_eval(&g,inputs[2])==UINT32_MAX-3u);
    emit_case(&g,4);
    while (g.n<160) gp_op(&g,GP_XOR,g.n-1,g.n-2,0);
    assert(gp_arg(&g,0)==-1); emit_case(&g,158);
    puts("int main(void){for(unsigned i=0;i<sizeof x/sizeof *x;++i){");
    for (int j=0; j<cases; ++j)
        printf("if(f%d(x[i][0],x[i][1],x[i][2],x[i][3],1)!=y%d[i]){"
               "fprintf(stderr,\"case %d row %%u\\n\",i);return 1;}\n",j,j,j);
    printf("}puts(\"OK: %d graphs x %d rows\");}\n",cases,rows);
    free(program.s);
    return ferror(stdout);
}
