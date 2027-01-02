// Separate process imports only this verifier. No compiler evaluator is linked.
#define main old_course
#include "../native43/course.c"
#undef main
#define main old_judge
#include "../native43/judge.c"
#undef main

int sample(uint64_t seed,int *dst) {
    Pair p[TRAIN]; examples(p,seed);
    for(int k=0;k<TRAIN;k++)dst[k]=(p[k].x+28)*57+p[k].y+28;
    return TRAIN;
}
int truth_grid(const char *s,int id,int64_t *dst) {
    size_t n=strlen(s);
    if(id<0||id>100||(!id&&(!n||n>95)))return -1;
    for(int x=-28;x<=28;x++)for(int y=-28;y<=28;y++,dst++){
        if(id)*dst=target(id,x,y);
        else if(!evaluate(s,n,x,y,dst))return -1;
    }
    return 0;
}
int witness(const char *s,const int64_t *grid,int64_t *bad) {
    size_t n=strlen(s);
    if(!n||n>95)return -1;
    for(int i=0;i<3249;i++){
        if(!evaluate(s,n,i/57-28,i%57-28,bad))return -1;
        if(*bad!=grid[i])return i+1;
    }
    return 0;
}
