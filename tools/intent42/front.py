"""Experimental finite, pure event comprehensions. No user expression is evaluated by Python."""
import ast
from dataclasses import dataclass
import operator
import re

ID=r'[A-Za-z][A-Za-z0-9_]*'
AR={ast.Add:('+',operator.add),ast.Sub:('-',operator.sub),ast.Mult:('*',operator.mul),
    ast.FloorDiv:('/',operator.floordiv),ast.Mod:('%',operator.mod)}
CMP={ast.Eq:('==',operator.eq),ast.NotEq:('!=',operator.ne),ast.Gt:('>',operator.gt),
     ast.GtE:('>=',operator.ge),ast.Lt:('<',operator.lt),ast.LtE:('<=',operator.le)}
CALL={'gap':lambda x,y:abs(x-y),'min':min,'max':max}

def require(test,message):
    if not test: raise ValueError(message)

def uint(value):
    require(type(value)==int and 0<=value<2**32,'intermediate outside unsigned 32-bit range')
    return value

def parse_expr(text,known,fields,binders):
    root=ast.parse(text,mode='eval').body
    def lower(node,condition=False):
        if condition:
            require(isinstance(node,ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in CMP,
                    'expected one integer comparison')
            return 'cmp',type(node.ops[0]),lower(node.left),lower(node.comparators[0])
        if isinstance(node,ast.Constant): return 'lit',uint(node.value)
        if isinstance(node,ast.Name) and node.id in known: return 'ref',known[node.id]
        if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name):
            alias=node.value.id
            require(alias in binders and node.attr in fields,'unknown event field')
            return 'field',binders.index(alias),node.attr
        if isinstance(node,ast.BinOp) and type(node.op) in AR:
            return 'binary',type(node.op),lower(node.left),lower(node.right)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in CALL:
            require(len(node.args)==2 and not node.keywords,'expected two arguments')
            return 'call',node.func.id,lower(node.args[0]),lower(node.args[1])
        if isinstance(node,ast.IfExp):
            return 'if',lower(node.test,True),lower(node.body),lower(node.orelse)
        raise ValueError('unsupported expression or effect: '+ast.unparse(node))
    return lower(root)

def evaluate(node,args,env):
    tag,a,*other=node
    if tag=='lit': return a
    if tag=='ref': return env[a]
    if tag=='field': return args[a][other[0]]
    if tag=='if': return evaluate(other[0 if evaluate(a,args,env) else 1],args,env)
    x,y=(evaluate(t,args,env) for t in other)
    if tag=='cmp': return CMP[a][1](x,y)
    if tag=='call': return CALL[a](x,y)
    if a in (ast.Mod,ast.FloorDiv): require(y,'division by zero')
    return uint(AR[a][1](x,y))

@dataclass
class Spec:
    stream:str
    fields:dict
    size:int
    binders:list
    mode:str
    terms:list

    def decode(self,x):
        return {key:lo+(x//scale)%count for key,(lo,count,scale) in self.fields.items()}

    def encode(self,record):
        require(isinstance(record,dict) and record.keys()==self.fields.keys(),'wrong fields in input')
        result=0
        for key,(lo,count,scale) in self.fields.items():
            v=record[key]
            require(type(v)==int and lo<=v<lo+count,'invalid input value for '+key)
            result+=(v-lo)*scale
        return result

    def matrix(self):
        # Prove totality over every field combination, even pairs that have
        # never occurred in a sample. Unused machine codes alias valid inputs.
        rows=[self.decode(x) for x in range(self.size)]
        result=[]
        for i,a in enumerate(rows):
            row=[]
            for j,b in enumerate(rows if len(self.binders)==2 else rows[:1]):
                values=[]
                try:
                    for term in self.terms: values.append(evaluate(term,[a,b],values))
                    require(values[-1]<=65535,'contribution exceeds 65535')
                except ValueError as e:
                    raise ValueError(f'records {a}, {b}: {e}') from e
                row.append(values[-1])
            result.append(row)
        return [tuple(result[a%self.size][b%len(result[0])] for b in range(64)) for a in range(64)]

    def goodboy(self):
        lines=[];serial=0
        def emit(t,block):
            nonlocal serial
            tag,a,*other=t
            if tag=='lit': return str(a)+'u'
            if tag=='ref': return f'im{a}'
            if tag=='field':
                lo,count,scale=self.fields[other[0]]
                return f"(({'ab'[a]} / {scale}u) % {count}u + {lo}u)"
            if tag=='if':
                v=f'ic{serial}';serial+=1
                pred=emit(a,block)
                block.append(f'var {v} = 0u;')
                block.append('if '+pred+' {')
                block.append(v+' = '+emit(other[0],block)+';')
                block.append('} else {')
                block.append(v+' = '+emit(other[1],block)+';')
                block.append('}')
                return v
            x,y=(emit(t,block) for t in other)
            if tag=='call': return f'intent_{a}({x}, {y})'
            op=(CMP if tag=='cmp' else AR)[a][0]
            return f'({x} {op} {y})'
        for i,t in enumerate(self.terms):
            x=emit(t,lines)
            lines.append(f'let im{i} = {x};')
        return """fn intent_min(a: u32, b: u32) -> u32 { if a < b { return a; } return b; }
fn intent_max(a: u32, b: u32) -> u32 { if a > b { return a; } return b; }
fn intent_gap(a: u32, b: u32) -> u32 { if a > b { return a-b; } return b-a; }
fn charge(a: u32, b: u32) -> u32 {
    """+'\n    '.join(lines)+f'\n    return im{len(self.terms)-1};\n}}\n'

def parse(text):
    lines=[s.split('#',1)[0].strip() for s in text.splitlines()]
    lines=list(filter(bool,lines))
    require(len(lines)>=2,'expected a stream and an aggregate')
    schema=re.fullmatch(rf'stream\s+({ID})\s*\((.*)\)',lines[0])
    require(schema,'expected stream Name(field: low..high, ...)')
    fields={};size=1
    for item in schema[2].split(','):
        field=re.fullmatch(rf'\s*({ID})\s*:\s*(\d+)\s*\.\.\s*(\d+)\s*',item)
        require(field and field[1] not in fields,'invalid or duplicate field')
        lo,hi=uint(int(field[2])),uint(int(field[3]))
        require(lo<=hi and size*(hi-lo+1)<=64,'expected 1..64 possible records')
        fields[field[1]]=(lo,hi-lo+1,size)
        size*=hi-lo+1
    head=re.fullmatch(rf'(total|running)\s*=\s*sum\s+(.+?)\s+for\s+({ID})(?:\s*,\s*({ID}))?\s+in\s+({ID})(?:\s+where\s+({ID})\s+before\s+({ID}))?',lines[-1])
    require(head and head[5]==schema[1],'expected a sum over the declared stream')
    if head[4]:
        require(head[3]!=head[4] and {head[3],head[4]}=={head[6],head[7]},
                'two occurrences require an explicit strict order')
        binders=[head[6],head[7]]
    else:
        require(not head[6],'one occurrence cannot precede itself')
        binders=[head[3]]
    known={};terms=[]
    for line in lines[1:-1]:
        let=re.fullmatch(rf'let\s+({ID})\s*=\s*(.+)',line)
        require(let and let[1] not in known and let[1] not in binders,'bad or duplicate let')
        terms.append(parse_expr(let[2],known,fields,binders))
        known[let[1]]=len(terms)-1
    terms.append(parse_expr(head[2],known,fields,binders))
    return Spec(schema[1],fields,size,binders,head[1],terms)
