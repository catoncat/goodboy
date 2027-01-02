"""Front-end-only validation, escaping buffers, recursive calls and decimals."""
import argparse
import os
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PURE = '''
fn main() {
    var n = 0u;
    each i in 9u { n = n + left(i); }
    if n != 5u { panic("parity"); }
}
fn left(n: u32) -> u32 {
    if n == 0u { return 1u; }
    return right(n - 1u);
}
fn right(n: u32) -> u32 {
    if n == 0u { return 0u; }
    return left(n - 1u);
}
'''
ALLOC = PURE.replace('return 1u;', 'return len(show(n));')
PROG = r'''
fn tag(b: Buffer) -> Buffer { b.append_byte(84u); return b; }
fn next(b: Buffer) -> u32 { b.append_byte(65u); return 66u; }
fn main() -> int {
    let out = buffer(1u);
    tag(out).append_byte(next(out));
    let before = out.contents();
    if before != "TAB" { panic("evaluation order"); }
    out.append_byte(0u);
    out.append_text(out.contents());
    if before != "TAB" || out.contents() != "TAB\0TAB\0" { panic("snapshot"); }
    each i in 45u {
        let tmp = buffer(0u);
        each j in 3u { tmp.append_text("a longer string"); }
        out.append_text(tmp.contents());
    }
    if len(out.contents()) != 2033u { panic("outer lifetime"); }
    let fs = new f64[2u];
    fs[0u] = -2.75;
    fs[1u] = sqrt(0.0625);
    if int(fs[0u]) != -2 || u32(fs[1u]) != 0u || 1.5.abs() != 1.5 {
        panic("float");
    }
    print(show(fs[0u] + fs[1u]));
    return 7;
}
'''
BYTES = r'''
fn take_values(n: u32) -> str {
    var count = n;
    bytes value by i in count {
        count = 0u;
        let ascii = show(i);
        yield (i * 71u + len(ascii)) & 255u;
    }
    return value;
}
fn main() {
    var bytes = "keep";
    bytes = bytes + " variable";
    if bytes != "keep variable" { panic("identifier"); }
    bytes empty by i in 0u { yield 500u; }
    if len(empty) != 0u { panic("empty"); }
    let a = new str[3u];
    each t in 3u {
        bytes chunk by i in t + 1u { yield 255u - i; }
        a[t] = chunk;
    }
    if a[2u][2u] != 253u || len(a[0u]) != 1u { panic("escape"); }
    let sizes = new u32[6u];
    sizes[1u] = 1u;
    sizes[2u] = 3u;
    sizes[3u] = 256u;
    sizes[4u] = 4097u;
    sizes[5u] = 65537u;
    each j in len(sizes) {
        let data = take_values(sizes[j]);
        if len(data) != sizes[j] { panic("bound changed"); }
        each i in len(data) {
            if data[i] != ((i * 71u + len(show(i))) & 255u) { panic("wrong byte"); }
        }
    }
}
'''

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('compiler', type=Path, nargs='?', default=ROOT/'build/goodboy')
    opts = p.parse_args()
    cc = opts.compiler.resolve()
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        app, src, raw = (tmp/n for n in ('app', 'probes.boy','old.boy'))
        raw.write_text('fn classic(n) { return n; }')
        def check(*paths, bad=''):
            r = run([cc, 'check', *paths], text=True, capture_output=True,
                    env=dict(os.environ, CC='/no-compiler-installed'))
            assert (r.returncode != 0) == bool(bad) and bad in r.stderr, (paths, r)
        src.write_text(PURE)
        check(src)
        check(src,raw,bad="expected ':'")
        raw.write_text('job classic(n: u32) -> u32 { return n; }')
        check(src,raw,bad="expected 'fn'")
        for op,why in [('0.01u','invalid decimal'), ('1.2e4','invalid decimal'),
                       ('9'*400+'.0','out of range'), ('0.'+'0'*400+'1','out of range'),
                       ('1.5 + 2','expected f64'), ('1.5 % 0.1','invalid f64'),
                       ('"a".byte(0u)','unknown function'),('"a"[0]','expected u32'),('buffer(1u).append_byte("1")','expected u32')]:
            src.write_text('fn main() { let a = '+op+'; }')
            check(src,bad=why)
        for stmt,why in [('bytes b by i in 3 { yield i; }','expected u32'),
                         ('bytes b by i in 3u { yield "42"; }','expected u32'),
                         ('bytes b by i in 3u { }','final yield')]:
            src.write_text('fn main() { '+stmt+' }')
            check(src,bad=why)
        for mode in ('build','release'):
            def execute(code, exitcode=0, output='', error='', marks=None):
                src.write_text(code)
                check(src)
                if marks is not None:
                    emitted = run([cc,'emit',src],check=True,capture_output=True,text=True).stdout
                    assert ('rc_rewind(' in emitted)==marks, emitted
                run([cc,mode,app,src],check=True)
                r = run([app],capture_output=True,text=True,timeout=5)
                assert (r.returncode,r.stdout)==(exitcode,output) and error in r.stderr, r
            run([cc,mode,app,ROOT/'examples/upper.boy'],check=True)
            raw_lines = b'aZ!\0' + '你好'.encode() + b'\n\ngoodboy'
            r = run([app],input=raw_lines,check=True,capture_output=True)
            assert r.stdout == raw_lines.upper() + b'\n', r
            execute(BYTES)
            execute('fn main() { bytes b by i in 257u { yield i; } }',2,error='invalid byte')
            execute(PURE,marks=False)
            execute(ALLOC,marks=True)
            execute(PROG,7,'-2.5\n')
            execute('fn main() { print(show(u32(-0.5))); }',2,error='outside u32')
            execute('fn main() { print(show(int(9223372036854775808.0))); }',2,error='outside int')
            run([cc,mode,app,ROOT/'examples/summary.boy'],check=True)
            r = run([app,*'24445579'],check=True,capture_output=True,text=True)
            assert r.stdout=='mean 5, stddev 2\n', r
    print('strict checking, decimal arithmetic, recursive effects, bytes, snapshots and method order passed')
if __name__=='__main__':
    main()
