#include "checked_runtime.h"

GbArray gb_matmul(GbArray a, GbArray b, U rows, U inner, U cols) {
    Z n = (Z)rows * cols;
    if ((Z)rows * inner != a.size || (Z)inner * cols != b.size || n > UINT32_MAX)
        fail("invalid matrix dimensions");
    F *out = rc_vector((size_t)n, sizeof *out);
    if (inner && n) rc_mm(out, a.data, b.data, rows, inner, cols);
    return (GbArray){out, (U)n};
}

void gb_moore(GbArray grid, U width, U height, U rounds, U birth, U survive) {
    _Static_assert(sizeof(bool) == sizeof(B), "binary grids require byte-sized booleans");
    if ((Z)width * height != grid.size) fail("invalid grid dimensions");
    rc_moore(grid.data, width, height, rounds, birth, survive);
}
