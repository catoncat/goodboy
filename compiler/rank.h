// Only prove a range for an explicit unsigned cast and a decimal literal.
// Unknown expressions still run exactly once and go through normal ordering.
static unsigned long long rank_width(int first, int end) {
    if (!is(first,"(") || !is(first+1,"U") || !is(first+2,")") || !is(first+3,"(")) return 0;
    int op = tokens[first+3].match+1;
    int shift = is(op,">") && is(op+1,">");
    if (!shift && !is(op,"&")) return 0;
    int last = op + 1 + shift;
    if (last+1 != end || tokens[last].size > 9) return 0;
    const char *digits = source + tokens[last].pos;
    if (*digits == '0' && tokens[last].size != 1) return 0;
    unsigned k=0;
    for (int p=0; p<tokens[last].size; ++p) {
        if (digits[p]<'0' || digits[p]>'9') return 0;
        k=k*10+digits[p]-'0';
    }
    if (!shift) return (unsigned long long)k+1;
    return k<32 ? 1ull << (32-k) : 0;
}

static int lower_rank(int i,int depth) {
    if (!depth || nvec > MAX_NAMES-2) error(i,"invalid rank declaration");
    char keys[96],ids[96],index[96];
    name(i+1,keys); need(i+2,","); name(i+3,ids);
    int j=i+4, rev=is(j,"reverse");
    j+=rev;
    need(j,"by"); name(j+1,index); need(j+2,"in"); need(j+3,"(");
    int count_end=tokens[j+3].match;
    need(count_end+1,"using"); need(count_end+2,"(");
    int expr_end=tokens[count_end+2].match;
    need(expr_end+1,";");
    unsigned long long width=rank_width(count_end+3,expr_end);
    fprintf(out,"const U __ra_n_%s=(",keys);
    emit(j+4,count_end,depth+1);
    fprintf(out,"), __ra_n_%s=__ra_n_%s; ",ids,keys);
    fprintf(out,"U *__ra_keys_%s=rc_vector(__ra_n_%s,sizeof(U)), *__ra_ids_%s=rc_vector(__ra_n_%s,sizeof(U)); ",keys,keys,ids,ids);
    fprintf(out,"{ RcRank __ra_rank=rc_rank_begin(__ra_keys_%s,__ra_n_%s,%lluULL); ",keys,keys,width);
    fprintf(out,"for(U %s=0;%s<__ra_n_%s;++%s) rc_rank_put(&__ra_rank,(",index,index,keys,index);
    emit(count_end+3,expr_end,depth+1);
    fprintf(out,")); rc_rank_finish(&__ra_rank,__ra_ids_%s,%d); } ",ids,rev);
    fprintf(out,"U *const %s=__ra_keys_%s, *const %s=__ra_ids_%s;",keys,keys,ids,ids);
    strcpy(vecs[nvec++].name,keys);
    strcpy(vecs[nvec++].name,ids);
    return expr_end+2;
}
