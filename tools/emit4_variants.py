"""Build one frozen experimental configuration of the Goodboy v0.3 frontend.

Called by emit4.py with the input tree, a new temporary directory and flags.
FPL reproduces the historical measurement before the self-comparison fix.
"""
from pathlib import Path
import sys
base=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir()
flags=sys.argv[3]
for f in base.glob('*'):
    if f.is_file(): (out/f.name).write_bytes(f.read_bytes())
def change(name,old,new):
    p=out/name
    text=p.read_text()
    if text.count(old)!=1: raise SystemExit(f'expected a Goodboy v0.3 header in {p}')
    p.write_text(text.replace(old,new))
def reset(name,start,end,s):
    p=out/name
    text=p.read_text()
    change(name,text[text.index(start):text.index(end,text.index(start)+1)],s)
if 'F' in flags:
    reset('checked.h','static const char *fmtstr','static int equal',r'''// Size and write small expressions in one pass. Retry only the long tail.
static const char *fmtstr(const char *fmt, ...) {
    char small[192];
    va_list a; va_start(a,fmt);
    int n=vsnprintf(small,sizeof small,fmt,a); va_end(a);
    if (n<0) exit(1);
    size_t size=(size_t)n+1;
    char *v=take(size);
    if (size<=sizeof small) memcpy(v,small,size);
    else {
        va_start(a,fmt); vsnprintf(v,size,fmt,a); va_end(a);
    }
    return v;
}
static void gen(const char *fmt, ...) {
    size_t room=sink->capacity-sink->n;
    va_list a; va_start(a,fmt);
    int n=vsnprintf(room ? sink->s+sink->n : NULL,room,fmt,a); va_end(a);
    if (n<0 || (size_t)n+sink->n > (64u<<20)) problem(*at,"generated code too large");
    if ((size_t)n>=room) {
        sink->capacity=(sink->n+(size_t)n+1)*2+4096;
        char *p=realloc(sink->s,sink->capacity);
        if (!p) { perror("goodboy"); exit(1); }
        sink->s=p;
        va_start(a,fmt); vsnprintf(p+sink->n,(size_t)n+1,fmt,a); va_end(a);
    }
    sink->n+=(size_t)n;
}
''')
if 'P' in flags:
    reset('expressions.h','static int priority(','static Expr binary(',r'''static int priority(const char *op) {
    if (!op[0]) return 0;
    if (!op[1]) {
        switch (op[0]) {
        case '|': return 3;
        case '^': return 4;
        case '&': return 5;
        case '<': case '>': return 7;
        case '+': case '-': return 9;
        case '*': case '/': case '%': return 10;
        default: return 0;
        }
    }
    if (op[2]) return 0;
    if (op[0]==op[1]) {
        if (op[0]=='|') return 1;
        if (op[0]=='&') return 2;
        if (op[0]=='<' || op[0]=='>') return 8;
    }
    if (op[1]=='=') {
        if (op[0]=='=' || op[0]=='!') return 6;
        if (op[0]=='<' || op[0]=='>') return 7;
    }
    return 0;
}
''')
if 'L' in flags or 'I' in flags:
    change('expressions.h','static Expr capture(','''// Checked functions have no references to the caller's locals. Loading a
// binding can therefore stay in the expression, even across calls. Loading
// an array element still takes an ordered snapshot because aliases can write.
static Expr direct_value(int t,const char *v) {
    return (Expr){t,v,NULL,UINT32_MAX,0,{0}};
}
static Expr capture(''')
    change('expressions.h','e=capture(v->field.type,name,v->writable?name:NULL);','''e=direct_value(v->field.type,name);
        e.place=v->writable?name:NULL;''')
    change('expressions.h','e=temporary(TY_BOOL,s);','e=direct_value(TY_BOOL,s);')
    change('expressions.h','Expr e=temporary(u?TY_U32:TY_INT,fmtstr','Expr e=direct_value(u?TY_U32:TY_INT,fmtstr')
    change('expressions.h','    char *params=take((size_t)n*20+1);','''    size_t bytes=1;
    for (int i=0;i<n;++i) bytes+=strlen(args[i].value)+1;
    char *params=take(bytes);''')
    change('statements.h','    if (each) gen("for (U v%d=0;v%d<%s;++v%d){\\n",index.id,index.id,n.value,index.id);',r'''    // Snapshot the bound before the first iteration, even for a bare var.
    if (each) gen("for (U v%d=0,b%d=%s;v%d<b%d;++v%d){\n",
                  index.id,index.id,n.value,index.id,index.id,index.id);''')
if 'I' in flags:
    change('expressions.h','static Expr capture(','''// Bounded inline trees keep long operator chains linear in source size.
// Only total, effect-free operations on already captured values belong here.
static Expr pure_value(int t,const char *v) {
    return strlen(v)<=160 ? direct_value(t,v) : temporary(t,v);
}
static Expr capture(''')
    change('expressions.h','Expr e=temporary(t,fmtstr("(U)(%s %s %s)",l,s,r));','Expr e=pure_value(t,fmtstr("((U)(%s %s %s))",l,s,r));')
    change('expressions.h','return temporary(t,fmtstr("(int64_t)((uint64_t)%s%s(uint64_t)%s)",l,s,r));','return pure_value(t,fmtstr("((int64_t)((uint64_t)%s%s(uint64_t)%s))",l,s,r));')
