"""Synthesize a reverse program from dependencies. No world-specific paths or tables."""
def synthesize(m):
    # A block outputs several columns. Forget all variable names and ask
    # which equations can be executed as decoders given values we already know.
    graph=[deps(f) for f in m]
    known=set();instructions=[]
    while len(known)<len(I):
        candidates=[]
        for j,scope in enumerate(graph):
            if len(scope-known)!=1 or len(scope)>3:continue
            i,=scope-known
            context=tuple(sorted(scope-{i}))
            table=[];row=[0]*6
            for v in product(R,repeat=len(context)):
                for k,c in zip(context,v):row[k]=c
                inv=[-1]*7
                for a in R:
                    row[i]=a;v0=val(m[j],row)
                    if inv[v0]!=-1:break
                    inv[v0]=a
                if -1 in inv:break
                table.extend(inv)
            else:
                candidates.append((len(table),i,j,context,bytes(table)))
        if not candidates:return
        _,i,j,context,table=min(candidates)
        instructions.append((i,j,context,table));known.add(i)
    return tuple(instructions)

def reverse_program(instructions):
    def back(t):
        s=[0]*6
        for i,j,context,table in instructions:
            at=0
            for k in context:at=at*7+s[k]
            s[i]=table[at*7+t[j]]
        return (tuple(s),)
    return back

def compile_model(m):
    fw,back=original_compile(m)
    if back:return fw,back
    program=synthesize(m)
    if program:return fw,reverse_program(program)
    return fw,None
