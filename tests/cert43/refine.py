"""Keep the first blind solver intact. Generate a second, independently replayable one."""
from pathlib import Path

def source():
    s=Path(__file__).with_name('question.boy').read_text()
    # Challenge with the completion of the entire measurement design. The
    # live four-way tables choose the next member of the prospective suffix.
    i=s.index('fn main()')
    s=s[:i]+'''fn shortlist(allowed: [u32], used: [u32]) {
    let plan = "00aaccf0653619875ebdd36b";
    each x in 256u { allowed[x] = 0u; }
    each k in 12u {
        let x = (16u*digit(plan[2u*k])+digit(plan[2u*k+1u])) ^ 255u;
        if used[x] == 0u { allowed[x] = 1u; }
    }
}
'''+s[i:]
    s=s.replace('if method > 7u','if method > 9u')
    i=s.index('                if (method == 6u')
    j=s.index('                    x = nextPoint(',i)
    s=s[:i]+'''                let hint = challenge(past, replies, t, 7u);
                if method == 7u { x = hint; }
                if method == 8u && t < 12u { x = hint; }
                if method == 9u && t < 12u {
                    let plan = "00aaccf0653619875ebdd36b";
                    x = digit(plan[2u*t])*16u + digit(plan[2u*t+1u]);
                }
                if x == 256u {
                    let allowed = protect(past, replies, t, method);
                    if method >= 8u && t >= 12u && hint != 256u {
                        shortlist(allowed, used);
                    }
'''+s[j:]
    # The repeating rule cannot become viable again after its first contradiction.
    s=s.replace('        each t in 24u {','        var answer = "?";\n        each t in 24u {')
    s=s.replace('''        }
        print(certify(cols, data, holes));''','''            if t >= 15u {
                answer = certify(cols, data, holes);
                if answer != "?" { break; }
            }
        }
        print("= " + answer);''')
    return s
if __name__=='__main__':print(source(),end='')
