// Checked streaming JSON and non-empty byte patterns.
GB_TYPE(TY_JSON, JsonReader, GbJson)
GB_TYPE(TY_REGEX, Regex, GbRegex)
GB_BIND(json_reader, gb_json_reader, TY_JSON, GB_ALLOC, 1, TY_STR)
GB_BIND(json_quote, gb_json_quote, TY_VOID, GB_ALLOC | GB_KEEP, 2, TY_BUFFER, TY_STR)
GB_BIND(json_expect, gb_json_expect, TY_VOID, 0, 2, TY_JSON, TY_STR)
GB_BIND(json_take, gb_json_take, TY_BOOL, 0, 2, TY_JSON, TY_U32)
GB_BIND(json_uint, gb_json_uint, TY_U32, 0, 1, TY_JSON)
GB_BIND(json_bool, gb_json_bool, TY_BOOL, 0, 1, TY_JSON)
GB_BIND(json_string_len, gb_json_string_len, TY_U32, 0, 1, TY_JSON)
GB_BIND(pattern, gb_pattern, TY_REGEX, GB_ALLOC, 1, TY_STR)
GB_BIND(match_end, gb_match_end, TY_U32, 0, 3, TY_REGEX, TY_STR, TY_U32)
GB_BIND(find_byte, gb_find_byte, TY_U32, 0, 3, TY_STR, TY_U32, TY_U32)
GB_BIND(fields, gb_fields, GB_ARRAY(TY_STR), GB_ALLOC, 1, TY_STR)

// Scanner copies share a byte cursor. Both next methods skip ASCII whitespace
// and return 257 for EOF. next_symbol consumes a single byte, while next_token
// groups decimal digits as 256. token_value retains the last such number as
// a wrapping u32 (initially 0), and offset includes skipped whitespace.
GB_TYPE(TY_SCANNER, Scanner, GbScanner)
GB_BIND(scanner, gb_scanner, TY_SCANNER, GB_ALLOC, 1, TY_STR)
GB_BIND(next_token, gb_next_token, TY_U32, 0, 1, TY_SCANNER)
GB_BIND(next_symbol, gb_next_symbol, TY_U32, 0, 1, TY_SCANNER)
GB_BIND(token_value, gb_token_value, TY_U32, 0, 1, TY_SCANNER)
GB_BIND(offset, gb_scan_offset, TY_U32, 0, 1, TY_SCANNER)
