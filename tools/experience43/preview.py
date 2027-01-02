"""Reproduce the local offline lab from the exact tested compiler snapshot."""
from pathlib import Path
from hashlib import sha256
import gzip, io, os, tarfile, tempfile

root=Path(__file__).resolve().parents[2]
base=root/'dist/goodboy-0.4.3-dual-preview.tar.gz'
expected='221d4c0ef09f0fe16c39b9208ebc7afb2dc4c8b52f5014f4be1e06ca1d708d08'
name='goodboy-0.4.3-offline-lab'
dst=base.with_name(name+'.tar.gz')
assert sha256(base.read_bytes()).hexdigest()==expected
entries={}
with tarfile.open(base) as snapshot:
    for member in snapshot:
        assert member.isfile()
        rel=member.name.split('/',1)[1]
        entries[rel]=snapshot.extractfile(member).read()
for folder in ('tools/experience43','tests/experience43','evidence/experience43','evidence/dual43'):
    for p in (root/folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.name!='.DS_Store':
            assert not p.is_symlink()
            entries[p.relative_to(root).as_posix()]=p.read_bytes()
for p in (base, base.with_suffix('.gz.sha256')):
    entries[p.relative_to(root).as_posix()]=p.read_bytes()
entries['README.md']=('''# Goodboy offline study

Build and run the search experiment from this directory. The independent checks in the final command require Python 3.

```sh
make -s -j1 kit
sh tests/experience43/offline.sh
make -s -j1 dual-test
```

See [history corrections and planning](evidence/dual43/README.md) and [learning from 100 problems](evidence/experience43/README.md). The original source kit and checksum are in `dist/`.

''').encode()+entries['README.md']
with tempfile.TemporaryDirectory(dir=dst.parent) as work:
    tmp=Path(work)/'kit'
    with tmp.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as archive:
            for file,data in sorted(entries.items()):
                info=tarfile.TarInfo(f'{name}/{file}')
                info.size=len(data)
                info.mode=0o755 if file=='compiler/goodboy' or file.endswith('.sh') else 0o644
                archive.addfile(info,io.BytesIO(data))
    os.replace(tmp,dst)
digest=sha256(dst.read_bytes()).hexdigest()
dst.with_suffix('.gz.sha256').write_text(f'{digest}  {dst.name}\n')
print(dst.name,dst.stat().st_size,digest)
