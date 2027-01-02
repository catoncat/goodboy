"""Independent boundary, output, alias and resource checks for trial calls."""
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CASES = {
    "reservation": (b"", b"754 837 837\n837 837\n12 837\n"),
    "shuttle": (b"", b"15 22\n31 44\n31\n10 20\n"),
    "labels": (b"A\0B\nxyz\ndone\n", b"ink A\0B\npaid 41 45\nink xyz\npaid 41 45\n"
               b"A\0B/\0B>\nxyz/yz>\n45 40\ndone\n"),
    "tariff": (b"", b"fee 12\n"),
    "claims": (b"", b"open\n4560\n"),
    "shortfall": (b"1\n", b"audit\n"),
}
INVALID = {
    "buffer_in": """fn size(b: Buffer) -> u32 { return len(contents(b)); }
fn main() { let n = trial size(buffer(4u)); print(show(n)); }""",
    "buffer_out_nested": """struct Badge { ink: Buffer }
struct Box { badges: [Badge] }
fn pack() -> Box {
    let badges = new Badge[1u];
    badges[0u] = Badge(buffer(4u));
    return Box(badges);
}
fn main() { let box = trial pack(); print(show(len(box.badges))); }""",
    "builtin": """fn main() { let n = trial len("pick"); print(show(n)); }""",
    "constructor": """struct Ticket { number: int }
fn main() { let t = trial Ticket(42); print(show(t.number)); }""",
    "file_in_nested": """struct Desk { slips: [File] }
fn count(desks: [Desk]) -> u32 { return len(desks); }
fn main() {
    let desks = new Desk[0u];
    let n = trial count(desks);
    print(show(n));
}""",
    "file_out": """fn spool() -> File { return temp_file(); }
fn main() { let f = trial spool(); file_close(f); }""",
    "method": """struct Sale { cost: int }
fn price(s: Sale) -> int { return s.cost; }
fn main() { let s = Sale(5); let v = trial s.price(); print(show(v)); }""",
    "qualified": """fn main() { let n = trial ::len("pick"); print(show(n)); }""",
    "scanner_in": """fn first(s: Scanner) -> u32 { return next_symbol(s); }
fn main() { let c = trial first(scanner("tea")); print(show(c)); }""",
    "void": """fn notify() { print("sent"); }
fn main() { let unused = trial notify(); }""",
}


def few_files():
    _, hi = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (32 if hi < 0 else min(hi, 32), hi))


def swatches(exe, count):
    with tempfile.TemporaryFile() as out, subprocess.Popen([exe, str(count)], stdout=out) as p:
        _, rc, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(rc)
        assert not p.returncode
        out.seek(0)
        expected = bytes(65 + (i+j) % 26 for i in range(count) for j in (32767,0,1))
        assert out.read() == expected + b"/1\n"
    return usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def check(driver, tmp):
    exe = tmp / 'exercise'
    sample = tmp / 'case.boy'
    for name, source in INVALID.items():
        sample.write_text(source)
        result = subprocess.run([driver,'check',sample], capture_output=True)
        assert result.returncode > 0 and b'error:' in result.stderr, name
    for mode in ('build', 'release'):
        for name, (feed, expected) in CASES.items():
            subprocess.run([driver,mode,exe,HERE/(name+'.boy')], check=True)
            result = subprocess.run([exe], input=feed, capture_output=True,
                                    preexec_fn=few_files if name=='claims' else None)
            if name == 'shortfall':
                assert result.returncode > 0 and b'bounds' in result.stderr
            else:
                assert result.returncode == 0, (name, result.stderr)
            assert result.stdout == expected, (name, result.stdout)
    # Keep just three bytes from each trial. The control has identical output.
    src = (HERE/'swatches.boy').read_text()
    for mode in ('trial','snapshot'):
        sample.write_text(src if mode=='trial' else
                          src.replace('trial swatch(palette, n)', 'swatch(snapshot(palette), n)'))
        subprocess.run([driver,'release',exe,sample], check=True)
        small, large = [swatches(exe,n) for n in (4,128)]
        print(mode, 'swatch peak RSS in bytes', small, large)
        if mode == 'trial':
            assert large-small < 9*1024*1024
    print('Trial isolation, cyclic results, nested file lifetimes and diagnostics passed.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit("enable assertions")
    with tempfile.TemporaryDirectory() as work:
        check(Path(sys.argv[1]).resolve(), Path(work))
