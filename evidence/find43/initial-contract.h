#ifndef GOODBOY_DRAFT
#define GOODBOY_DRAFT
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
/* A batch of observations. Raw source and unqueried truth are deliberately absent.
   Inputs x[r][i] satisfy 0<=x<dim[i], dim is 1 for unused axes. No duplicate row.
   1..4 axes, total product 1..4096. n=1..96, values arbitrary uint32_t. */
typedef struct { int arity,total,n; uint32_t dim[4]; const uint32_t (*x)[4]; const uint32_t *y; } GbFacts;
enum { GP_LIT,GP_ARG,GP_ADD,GP_SUB,GP_MUL,GP_AND,GP_OR,GP_XOR,GP_SHL,GP_SHR,GP_MOD,GP_DIV,GP_EQ,GP_LT,GP_IF };
typedef struct { int op,a,b,c; uint32_t imm; } GbNode;
typedef struct { int n; GbNode node[160]; } GbGuess;
/* The last node is the result. Allocate with gp_lit, gp_arg and gp_op.
   operands are 0-based indexes of earlier nodes, c only used by IF; EQ and LT
   yield 0/1 unsigned, IF chooses nonzero ? b : c; wrap uint32_t. MOD and DIV
   need nonzero literal RHS and shifts a literal <32. No unused node for scoring.
   False from proposer means abstain. Host rejects overflow or sample mismatch. */
static inline int gp_put(GbGuess *g,GbNode v) {
    if(g->n>=160)return -1;
    g->node[g->n]=v;return g->n++;
}
static inline int gp_lit(GbGuess *g,uint32_t value) {return gp_put(g,(GbNode){GP_LIT,0,0,0,value});}
static inline int gp_arg(GbGuess *g,int i) {return gp_put(g,(GbNode){GP_ARG,0,0,0,(uint32_t)i});}
static inline int gp_op(GbGuess *g,int op,int a,int b,int c) {return gp_put(g,(GbNode){op,a,b,c,0});}
#endif
