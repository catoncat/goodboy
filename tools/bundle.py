"""Build a deterministic source kit with no benchmark inputs or cached objects."""
from pathlib import Path
import gzip
import hashlib
import io
import os
import re
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'goodboy-main'
TESTS = ('checked.mk documentation.py frontend.py order.c plain.c matrix3.c cache3.c calculator.py '
         'programs.py proven_rank.c rank.boy rank_test.py rc_fold.c recurrences.py '
         'regions.py semantics.py squeeze.c stencil.c stream_rank.c typed_rank.py '
         'emit4.py emit41.py incremental41.py big41.py v4_language.py lru42.c regex42.c lang42.py native42.py text42.py '
         'api_numbers.py api_data.py api_library.py api_text.py').split()


def source_files():
    yield 'README.md', ROOT/'packaging/README.md'
    yield 'Makefile', ROOT/'Makefile'
    yield 'METHODS.md', ROOT/'METHODS.md'
    yield 'logo.svg', ROOT/'design/goodboy.svg'
    yield 'LANGUAGE.md', ROOT/'LANGUAGE.md'
    yield 'GUIDE.md', ROOT/'GUIDE.md'
    yield 'COMMANDS.md', ROOT/'COMMANDS.md'
    yield 'examples/INSTRUMENTS.md', ROOT/'examples/INSTRUMENTS.md'
    for name in ('ACTION.md', 'EDITS.md', 'PRACTICE.md', 'QUAY.md'):
        yield f'design/{name}', ROOT/'design'/name
    # Small, passive practice fixtures for the offline demonstration and judges.
    for name in ('course.mem', 'shuffled.mem', 'revised/course.mem',
                 'revised/shuffled.mem', 'final/course.mem', 'final/course.txt',
                 'final/growth.tsv', 'final/fixed.mem', 'final/shuffled.mem',
                 'final/final1.log', 'final/final2.log'):
        yield f'evidence/practice43/{name}', ROOT/'evidence/practice43'/name
    yield 'tests/dual43.sh', ROOT/'tests/dual43.sh'
    for folder in ('action43', 'edits43', 'practice43', 'decide43', 'world'):
        for src in sorted((ROOT/'tests'/folder).rglob('*')):
            # These diagnostics require the full development data archive.
            if folder == 'practice43' and src.name in ('clockaudit.py','ablate.py','permutation.py'):
                continue
            if src.suffix in ('.boy','.py','.sh','.c','.md','.in','.tsv','.sha256') or (
                    folder == 'world' and src.relative_to(ROOT).as_posix() == 'tests/world/estuary/forks.json'):
                yield src.relative_to(ROOT).as_posix(), src
    # The harbor is entirely offline by default. Ship the small, synthetic
    # fixtures and validated receipts as well as the optional transport.
    for directory in ('tools/quay43', 'tests/quay43', 'evidence/quay43'):
        for src in sorted((ROOT/directory).rglob('*')):
            if src.suffix in ('.sh','.boy','.py','.md','.tsv','.txt','.sha256','.json','.html','.png'):
                yield src.relative_to(ROOT).as_posix(), src
    for folder in ('tests/wasm', 'tools/wasm'):
        for src in sorted((ROOT/folder).iterdir()):
            if src.suffix in ('.boy', '.js', '.cjs', '.sh'):
                yield src.relative_to(ROOT).as_posix(), src
    for folder in ('compiler/relations', 'stdlib/methods', 'tests/discovery', 'examples/estuary'):
        for src in sorted((ROOT/folder).rglob('*')):
            if src.suffix in ('.boy', '.py', '.h', '.c', '.csv', '.sh'):
                yield src.relative_to(ROOT).as_posix(), src
    for folder in ('compiler','runtime','stdlib','examples'):
        for src in sorted((ROOT/folder).iterdir()):
            if src.suffix in ('.boy','.test','.h','.c','.py') or src.name=='goodboy':
                yield f'{folder}/{src.name}', src
    for name in TESTS:
        yield f'tests/{name}', ROOT/'tests'/name
    native = ROOT/'tests/native43'
    for name in ('first.boy','second.boy'):
        yield f'tests/native43/apps/{name}', native/'apps'/name
    for src in sorted(native.glob('*.boy')):
        yield f'tests/native43/{src.name}', src
    for name in ('language.sh', 'offline.sh', 'discovery.sh'):
        yield f'tests/native43/{name}', native/name
    yield 'tools/kit-linux.sh', ROOT/'tools/kit-linux.sh'
    yield 'tools/town.sh', ROOT/'tools/town.sh'


def main():
    dst = ROOT/'dist'
    dst.mkdir(exist_ok=True)
    path = dst/f'{NAME}.tar.gz'
    with tempfile.TemporaryDirectory(dir=dst) as tmp:
        stage = Path(tmp)/path.name
        with stage.open('wb') as raw, gzip.GzipFile(fileobj=raw,filename='',mode='wb',mtime=0) as stream:
            with tarfile.open(fileobj=stream,mode='w|',format=tarfile.USTAR_FORMAT) as archive:
                for name,src in source_files():
                    if src.is_symlink() or not src.is_file():
                        raise ValueError(f'unexpected source {src}')
                    data = src.read_bytes()
                    # The kit places its introduction one level above packaging/.
                    if name == 'README.md':
                        data = data.replace(b'](../', b'](').replace(b'src="../', b'src="')
                    # Preserve the byte-for-byte research snapshots. Omit
                    # indentation on otherwise blank lines in public headers.
                    if src.suffix == '.h':
                        data = re.sub(rb'(?m)^[ \t]+$', b'', data)
                    info = tarfile.TarInfo(f'{NAME}/{name}')
                    info.mode = 0o755 if name=='compiler/goodboy' or name.endswith('.sh') else 0o644
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
        os.replace(stage,path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix('.gz.sha256').write_text(f'{digest}  {path.name}\n')
    print(digest, path.relative_to(ROOT))


if __name__ == '__main__':
    main()
