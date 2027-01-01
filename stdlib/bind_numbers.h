#ifndef GOODBOY_BIND_NUMBERS_H
#define GOODBOY_BIND_NUMBERS_H

// Left and right are row-major. The result always has independent storage.
GbArray gb_matmul(GbArray a, GbArray b, U rows, U inner, U cols);
// Mutate a toroidal grid using two masks indexed by live-neighbor count.
void gb_moore(GbArray grid, U width, U height, U rounds, U birth, U survive);

#endif
