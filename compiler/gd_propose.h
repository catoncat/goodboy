#include "gd_corner.h"
#include "gd_bands.h"
#include "gd_period.h"
#ifndef GD_EXPERIMENT
#include "gp_f.h"
#include "gp_k.h"
#endif
typedef int (*GdMaker)(const GbFacts *,GbGuess *);
typedef struct { const char *name; GdMaker make; } GdPolicy;
static const GdPolicy gd_policies[]={
#ifdef GD_EXPERIMENT
    GD_EXPERIMENT
#else
    {"features",gp_f},
    {"knots",gp_k},
#endif
    {"period",gd_period},
    {"interval",gd_bands},
    {"residual",gd_corner}
};
