#ifndef GOODBOY_STENCIL_H
#define GOODBOY_STENCIL_H

/* Apply a binary Moore-neighborhood rule to a row-major torus in place.
 * Bit k of birth (dead center) or survive (live center) gives the new
 * value for k live neighbors. All eight directions count even on tiny grids. */
void rc_moore(B *cells, U width, U height, U rounds, U birth, U survive);

#endif
