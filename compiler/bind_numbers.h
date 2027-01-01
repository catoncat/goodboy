GB_BIND(matmul, gb_matmul, GB_ARRAY(TY_F64), GB_ALLOC, 5, GB_ARRAY(TY_F64), GB_ARRAY(TY_F64), TY_U32, TY_U32, TY_U32)
GB_BIND(moore, gb_moore, TY_VOID, GB_ALLOC, 6, GB_ARRAY(TY_BOOL), TY_U32, TY_U32, TY_U32, TY_U32, TY_U32)
GB_BIND(trailing_zeros, gb_trailing_zeros, TY_U32, 0, 1, TY_U32)
