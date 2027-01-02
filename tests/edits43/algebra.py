"""Challenge inferred update laws without exposing the answer to the compiler."""
from pathlib import Path
import itertools
import random
import subprocess
import tempfile

GB = Path("build/goodboy").resolve()
# Each entry holds a Goodboy definition, a separate observation and the class
# of plan expected. Failing to synthesize must not silently count as success.
examples = []
def case(definition, judge, route):
    examples.append((definition, judge, route))

def pairs(expr, cost, route):
    case("sum b in xs { sum a in before b { " + expr + " } }",
         lambda xs: sum(cost(a, b) for a, b in itertools.combinations(xs, 2)), route)

D = "position delta"
W = "interval summaries"
F = "split products"
pairs("a * (b + 1u)", lambda a, b: a * (b + 1), D)
pairs("3u + a * a - (b | 4u)", lambda a, b: 3 + a*a - (b | 4), D)
pairs("a * a * b + a * b * b", lambda a,b: a*a*b + a*b*b, D)
pairs("(a - b) * (a - b)", lambda a,b: (a-b)**2, D)
pairs("(a & 7u) * (b + 1u)", lambda a, b: (a & 7) * (b+1), W)
pairs("a * a * b + a * b * b * 2u", lambda a,b: a*a*b + 2*a*b*b, W)
pairs("a ^ b", lambda a,b: a ^ b, "batch replay")
case("7u + (sum x in xs { x }) * (sum y in xs { y })", lambda xs: 7+sum(xs)**2, D)
for power in (2, 3, 5, 8):
    factor = "(sum a in before z { a })"
    body = "sum z in xs { z * " + " * ".join([factor] * power) + " }"
    case(body, lambda xs, p=power: sum(z*sum(xs[:i])**p for i,z in enumerate(xs)), F)
case("sum z in xs { (sum b in before z { sum a in before b { a*z + b } })"
     " * (sum y in before z { y - 1u }) }",
     lambda xs: sum(sum(a*z+b for a,b in itertools.combinations(xs[:i],2)) *
                    sum(y-1 for y in xs[:i]) for i,z in enumerate(xs)), F)
case("sum z in xs { sum b in before z { (sum a in before b { a + z })"
     " * (sum x in before b { b - x }) } }",
     lambda xs: sum(sum(sum(a+z for a in xs[:j])*sum(b-x for x in xs[:j])
                        for j,b in enumerate(xs[:i])) for i,z in enumerate(xs)), F)

def program():
    functions, watches, ops = [], [], ["", "", ""]
    for j,(expr,_,_) in enumerate(examples):
        functions.append(f"fn q{j}(xs:[u32]) -> u32 {{ return {expr}; }}")
        watches.append(f"watch v{j} = q{j} with edits;")
        ops[0] += f"append v{j}, x;"
        ops[1] += f"replace v{j}, pos, x;"
        ops[2] += f"undo v{j};"
    return "\n".join(functions) + "\nfn main(){\n" + "\n".join(watches) + """
    while true {
      print(""" + ' + " " + '.join(f"show(v{i})" for i in range(len(examples))) + """);
      let line=read_line(); if eof() { break; }
      let s=scanner(line);
      let op=s.next_symbol();
      if op==45u { """ + ops[2] + """ } else {
        if s.next_token()!=256u {panic("number");}
        if op==43u {
          let x=s.token_value();
          """ + ops[0] + """
        } else {
          let pos=s.token_value();
          if s.next_token()!=256u {panic("number");}
          let x=s.token_value();
          """ + ops[1] + """
        }
      }
    }
    }
    """

def trace():
    rng = random.Random(12259)
    for values in itertools.product([0,1,3],repeat=3):
        for x in values:
            yield '+ ' + str(x)
        yield '= 0 4294967295'
        yield '= 1 2147483651'
        yield from ['-']*3
    for _ in range(15):
        yield '+ ' + str(rng.getrandbits(32))
    for _ in range(70):
        yield f'= {rng.randrange(15)} {rng.getrandbits(32)}'

def answers(operations):
    xs = []
    for op in [""]+operations:
        if op.startswith("+"):
            xs.append(int(op[2:]))
        elif op.startswith("="):
            _,i,x = op.split()
            xs[int(i)] = int(x)
        elif op:
            xs.pop()
        yield [judge(xs) & 0xffffffff for _,judge,_ in examples]

with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    src=td/"methods.boy"
    src.write_text(program())
    ops=list(trace())
    expected=list(answers(ops))
    for flags in ([], ["--history=tree"], ["--history=batch"]):
        exe=td/"run"
        result=subprocess.run([GB,"build",exe,"--explain",*flags,src],
                              check=True,text=True,stderr=subprocess.PIPE)
        if not flags:
            for i,(_,_,route) in enumerate(examples):
                assert any(line.startswith(f"edit q{i}:") and route in line
                           for line in result.stderr.splitlines()), (i,route,result.stderr)
        lines=subprocess.check_output([exe],input="\n".join(ops)+"\n",text=True).splitlines()
        assert len(lines)==len(expected)
        for k,line in enumerate(lines):
            got=list(map(int,line.split()))
            assert got==expected[k], (flags,k,got,expected[k])
    print(f"algebra: {len(examples)} definitions x {len(expected)} states, auto/tree/batch match direct enumeration")
