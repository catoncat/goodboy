"""Check the native Linux linker's cache against fresh and relocated builds."""
import argparse
import os
from pathlib import Path
from random import Random
import shutil
import subprocess
from tempfile import TemporaryDirectory


def program(seed, count):
    rng = Random(seed)
    value = 0
    body = ['fn main() { var x = 0u;']
    for index in range(count):
        a, b = rng.getrandbits(32), rng.getrandbits(32)
        if index % 29 == 0:
            a = b = 0xffffffff
        body.append(f'x = (x * {a}u) ^ {b}u;')
        value = ((value * a) ^ b) & 0xffffffff
    return '\n'.join(body+['print(show(x)); }']), str(value)


def check(cc, root):
    src = root/'source file.boy'
    out = root/'a nested dir/bin/demo'
    cache = Path(str(out)+'.gbo')

    def build(text, answer, compiler=cc):
        src.write_text(text)
        subprocess.run([compiler, 'build', out, src], check=True, timeout=30)
        got = subprocess.check_output([out], text=True, timeout=5)
        assert got == answer + '\n', (got, answer)

    build('fn main() { print("zero"); }', 'zero')
    # Identical pool length and module length, different operations.
    build('fn main() { print(show(7u + 1u)); }', '8')
    build('fn main() { print(show(7u - 1u)); }', '6')
    build('fn main() { print("zero"); }', 'zero')
    old = root/'zero'
    old.hardlink_to(cache)
    build('fn main() { print("zero"); }', 'zero')
    assert old.samefile(cache), 'empty literal pool missed'
    # A much larger replacement module must still be allowed to publish a layout.
    build(*program(100, 1536))
    assert not old.samefile(cache)
    saved, first = root/'snapshot', root/'first.gbo'
    saved.hardlink_to(out)
    first.hardlink_to(cache)
    out.unlink()
    out.write_text('unrelated output')
    for seed in (1, 2, 199, 100):
        build(*program(seed, 1536))
        assert first.samefile(cache)
        fresh = root/'fresh'
        (root/'fresh.gbo').unlink(missing_ok=True)
        subprocess.run([cc, 'build', fresh, src], check=True, timeout=30)
        assert out.read_bytes() == fresh.read_bytes(), 'fresh and edited builds differ'
    assert saved.read_bytes() == out.read_bytes()
    assert subprocess.check_output([saved], text=True).strip() == program(100,1536)[1]

    # Force a new loader path without copying the full optimizer.
    relocated = root/'moved kit'
    relocated.mkdir()
    alt = relocated/'goodboy'
    shutil.copy2(cc, alt)
    for folder in ('sys','include','crt','dev'):
        (relocated/folder).symlink_to(cc.parent/folder)
    build(*program(1, 1536), compiler=alt)
    assert not first.samefile(cache)
    assert os.fsencode(relocated/'dev/libc.so') in out.read_bytes()
    build(*program(2, 1536), compiler=alt)
    build(*program(3, 1536))
    assert os.fsencode(cc.parent/'dev/libc.so') in out.read_bytes()
    shutil.rmtree(relocated)
    assert subprocess.check_output([out], text=True).strip() == program(3,1536)[1]

    cache.unlink()
    cache.write_bytes(b'ordinary user content')
    build(*program(26, 4))
    assert cache.read_bytes() == b'ordinary user content'
    cache.unlink()
    foreign = root/'private file'
    foreign.write_bytes(b'unrelated')
    cache.symlink_to(foreign)
    build(*program(27, 4))
    assert cache.is_symlink() and foreign.read_bytes() == b'unrelated'
    cache.unlink()
    prev = os.umask(0o002)
    try:
        build(*program(28, 4))
        assert cache.is_file() and cache.stat().st_mode & 0o077 == 0
    finally:
        os.umask(prev)
    # The output path can become a directory between builds.
    before = cache.read_bytes()
    out.unlink()
    out.mkdir()
    src.write_text('fn main() { print("new"); }')
    trial = subprocess.run([cc, 'build', out, src], capture_output=True, timeout=30)
    assert trial.returncode > 0 and cache.read_bytes() == before and out.is_dir()
    assert not list(out.parent.glob('.goodboy.*'))
    print('Native layout checks passed: no literals, 3073-word pools, duplicate values, '
          'moved kit, independent output, foreign files, symlinks and failed publication')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('compiler', type=Path)
    compiler = p.parse_args().compiler.resolve()
    with TemporaryDirectory(prefix='gb-link-') as root:
        check(compiler, Path(root))
