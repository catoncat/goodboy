// Intentionally included three times to declare type ids, type names and
// callable signatures. Each binding describes an ordinary library operation.
GB_TYPE(TY_BUFFER,Buffer,GbBuffer)
GB_BIND(argc,gb_argc,TY_U32,0,0,0)
GB_BIND(arg,gb_arg,TY_STR,0,1,TY_U32)
GB_BIND(read_line,gb_read_line,TY_STR,GB_ALLOC,0,0)
GB_BIND(eof,gb_eof,TY_BOOL,0,0,0)
GB_BIND(slice,gb_slice,TY_STR,0,3,TY_STR,TY_U32,TY_U32)
GB_BIND(parse,gb_parse,TY_INT,0,1,TY_STR)
GB_BIND(print,gb_print,TY_VOID,0,1,TY_STR)
GB_BIND(write,gb_write,TY_VOID,0,1,TY_STR)
GB_BIND(byte,gb_at,TY_U32,0,2,TY_STR,TY_U32)
GB_BIND(panic,gb_panic,TY_VOID,0,1,TY_STR)
GB_BIND(fnv1a,gb_fnv1a,TY_U32,0,1,TY_STR)
GB_BIND(chr,gb_chr,TY_STR,GB_ALLOC,1,TY_U32)
GB_BIND(buffer,gb_buffer,TY_BUFFER,GB_ALLOC | GB_FRESH,1,TY_U32)
GB_BIND(append_byte,gb_append_byte,TY_VOID,GB_ALLOC | GB_KEEP,2,TY_BUFFER,TY_U32)
GB_BIND(append_text,gb_append_text,TY_VOID,GB_ALLOC | GB_KEEP,2,TY_BUFFER,TY_STR)
GB_BIND(append_number,gb_append_number,TY_VOID,GB_ALLOC | GB_KEEP,2,TY_BUFFER,TY_U32)
GB_BIND(contents,gb_contents,TY_STR,0,1,TY_BUFFER)
GB_BIND(sqrt,sqrt,TY_F64,0,1,TY_F64)
GB_BIND(abs,fabs,TY_F64,0,1,TY_F64)
GB_BIND(acos,acos,TY_F64,0,1,TY_F64)
#include "bind_numbers.h"
#include "bind_data.h"
#include "bind_library.h"
#include "bind_text.h"
