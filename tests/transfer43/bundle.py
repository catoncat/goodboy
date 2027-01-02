"""Create a portable supplement without rewriting the earlier frozen experiment."""
import gzip
from hashlib import sha256
import io
import os
from pathlib import Path
import tarfile
import tempfile

root = Path(__file__).resolve().parents[2]
lab = root / 'dist/goodboy-0.4.3-offline-lab.tar.gz'
if sha256(lab.read_bytes()).hexdigest() != '9e6c2881e1dfb60ba0c07bae2d11721945eb8fa93f68be84f7dccadcea606cd3':
    raise SystemExit('Frozen compiler package changed')
folder = 'goodboy-0.4.3-transfer'
path = lab.with_name(folder + '.tar.gz')
files = [lab, lab.with_suffix('.gz.sha256')]
for sub in ['tests/transfer43', 'evidence/transfer43']:
    files.extend(p for p in (root/sub).rglob('*')
                 if p.is_file() and p.name != '.DS_Store' and '__pycache__' not in p.parts)
entries = {p.relative_to(root).as_posix():p.read_bytes() for p in files}
entries['README.md'] = '''# Search transfer to new maps

[Report](evidence/transfer43/README.md) · [Replay](evidence/transfer43/replay.html)

Run from the unpacked directory with a C compiler, Make, tar, a POSIX shell and Python 3.9 or later. The script uses the archived sources offline in a temporary directory.

```sh
sh tests/transfer43/recheck.sh
sh tests/transfer43/recheck.sh --all
```

The first command checks the [external maps](tests/transfer43/google/README.md). The second also checks course removal, permutations, fixed orders, relabeling and counterexamples. The original course, solver and compiler are under `dist/`.
'''.encode()
with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
    output = Path(tmp)/'out'
    with output.open('wb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tar:
            for rel,content in sorted(entries.items()):
                info = tarfile.TarInfo(folder+'/'+rel)
                info.size = len(content)
                info.mode = 0o755 if rel.endswith('.sh') else 0o644
                tar.addfile(info,io.BytesIO(content))
    os.replace(output,path)
digest = sha256(path.read_bytes()).hexdigest()
path.with_suffix('.gz.sha256').write_text(f'{digest}  {path.name}\n')
print(path.name, path.stat().st_size, digest)
