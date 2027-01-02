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
folder = 'goodboy-0.4.3-invariant'
path = lab.with_name(folder + '.tar.gz')
files = [lab, lab.with_suffix('.gz.sha256')]
files.extend(root/p for p in ('tests/transfer43/transfer.py', 'tests/transfer43/cavecheck.py', 'evidence/transfer43/unresolved.csv'))
for sub in ['tools/invariant43', 'tests/invariant43', 'evidence/invariant43', 'tests/transfer43/google']:
    files.extend(p for p in (root/sub).rglob('*')
                 if p.is_file() and p.name != '.DS_Store' and '__pycache__' not in p.parts)
entries = {p.relative_to(root).as_posix():p.read_bytes() for p in files}
entries['README.md'] = """# Equivalent problems and search costs

[Report](evidence/invariant43/README.md) · [Replay](evidence/invariant43/replay.html) · [Example output](evidence/invariant43/demo.txt)

The first command rebuilds the demonstration. The second checks the two test sets and eight rounds of search. The third adds controls, semantic checks and map replay.

```sh
sh tests/invariant43/recheck.sh --demo
sh tests/invariant43/recheck.sh
sh tests/invariant43/recheck.sh --all
```

Requires a C compiler, Make, a POSIX shell, tar and shasum or sha256sum. The last two commands also use Python 3.10 or later. The original compiler, solver and course are under `dist/`. See the [map license](tests/transfer43/google/README.md).
""".encode()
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
