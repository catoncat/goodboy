// Compile with the independent proposals. Product decisions use a fixed set.
#include "contract.h"
#include "independent/pa/gp_a.h"
#include "independent/pb/gp_b.h"
#include "independent/pc/gp_c.h"
#include "independent/pd/gp_d.h"
#include "independent/pe/gp_e.h"
#include "independent/pf/gp_f.h"
#include "independent/biask/gp_k.h"
#define GD_EXPERIMENT {"a",gp_a},{"b",gp_b},{"c",gp_c},{"d",gp_d},{"e",gp_e},{"f",gp_f},{"k",gp_k},
#include "frontend.c"
