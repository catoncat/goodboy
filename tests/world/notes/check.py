"""Exercise source identity and compare every notebook field with a separate oracle."""
from pathlib import Path
from statistics import median
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GB = ROOT / 'build/goodboy'


def run(*args, fails=None):
    result = subprocess.run([GB, *args], cwd=work, capture_output=True, text=True)
    if fails is None:
        assert result.returncode == 0, (args, result.stderr)
    else:
        assert result.returncode and fails in result.stderr, (args, result)
    return result.stdout


def imports():
    sub = work / 'books with spaces'
    sub.mkdir()
    main = sub / 'entry.boy'
    lib = sub / 'book.boy'
    caller = work / 'other.boy'
    lib.write_text('use std.notes; use "entry.boy"; fn read(n:Notes) -> u32 { return n.note_count(); }')
    caller.write_text('use "books with spaces/book.boy"; fn plus(n:Notes) -> u32 { return read(n)+1u; }')
    main.write_text('/* import graph */ use "../other.boy"; use "book.boy"; use std.notes;\n'
                    'fn main() { let n=notes_new(1u, 2u); print(show(plus(n))); }')
    alias = work / 'also.boy'
    alias.symlink_to(lib)
    # A dependency cycle, a diamond, a repeated root and two spellings of the same file.
    assert run('run', main, alias, lib) == '1\n'
    assert run('run', main) == '1\n'
    main.write_text('use std.notes; fn panic(q:u32) -> bool { return q>=6u; }\n'
                    'fn main(){ let n=notes_new(1u,2u); print(show(n.note_count())); }')
    assert run('run', main) == '0\n'
    lib.write_text('use "rate.boy";')
    (sub / 'rate.boy').write_text('fn rate() -> u32 { return 12u; }')
    (work / 'rate.boy').write_text('fn rate() -> u32 { return 17u; }')
    caller.write_text('fn main(){ print(show(rate())); }')
    assert run('run', caller, alias, lib) == '12\n'
    alias.unlink()
    os.link(lib, alias)
    assert run('run', caller, alias) == '17\n'
    for roots in [(alias, lib), (lib, alias)]:
        run('check', caller, *roots, fails='duplicate')
    for source, error in [
        ('use', 'relative .boy'), ('use std', "expected '.'"),
        ('use std.', 'library name'), ('use std.9;', 'library name'),
        ('use std.missing;', 'missing.boy'), ('use std.notes', "expected ';'"),
        ('use "x";', 'relative .boy'), ('use "/tmp/file.boy";', 'relative .boy'),
        ('use "ab\\\\c.boy";', 'without escapes'), ('use "lost.boy";', 'lost.boy'),
        ('// use "lost.boy";\nfn main(){ } use std.notes;', 'use'),
    ]:
        main.write_text(source)
        run('check', main, fails=error)
    main.write_text('use "book.boy"; fn main() {}')
    lib.write_text('use "entry.boy";\nfn main() {}')
    run('check', main, fails='duplicate')
    lib.write_text('use "entry.boy";\nfn wrong() -> u32 { return true; }')
    run('check', main, fails='book.boy:2:')
    print('Relative paths, cycles, library resolution and import diagnostics passed.')


def compare(bench):
    probes, programs = [], []
    for item, lib in [('scan', HERE / 'scan.boy'), ('indexed', ROOT / 'stdlib/notes.boy')]:
        exe = work / item
        run('release', exe, HERE / 'probe.boy', lib)
        probes.append(exe)
        if bench:
            programs.append(work / ('bench-' + item))
            run('release', programs[-1], HERE / 'bench.boy', lib)
    subprocess.run([sys.executable, '-B', HERE / 'oracle.py', *probes], check=True)
    if not bench:
        return
    print('case program words fill hot total past miss omit early (CPU microseconds)')
    for case, args in [('mixed', (8192, 128, 2048, 1)), ('single', (8192, 1, 512, 2)),
                       ('sparse', (8192, 128, 2, 1)), ('tiny', (1, 1, 8192, 0))]:
        seen, samples = set(), {p: [] for p in programs}
        for trial in range(6):
            for exe in programs[::(-1)**trial]:
                row = tuple(map(int, subprocess.check_output([exe, *map(str, args)]).split()))
                seen.add((row[0], row[9], *row[11:]))
                samples[exe].append(row[1:9])
        assert len(seen) == 1, (case, seen)
        for exe, records in samples.items():
            print(case, exe.name, *map(median, zip(*records)))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions must be enabled')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        os.environ['TMPDIR'] = str(work)
        imports()
        compare('--bench' in sys.argv)
