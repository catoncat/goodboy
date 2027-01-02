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
entries['README.md'] = '''# Goodboy · 冻结之后

[实验报告](evidence/transfer43/README.md) · [打开交互回放](evidence/transfer43/replay.html)

在解压后的目录下运行。需系统 C 编译器、Make、tar、POSIX shell 和 Python 3.9 或更新版本。使用包内冻结源代码，验证过程无需网络或模型。运行结果写进临时目录，退出时自动清理。

```sh
sh tests/transfer43/recheck.sh
sh tests/transfer43/recheck.sh --all
```

前者复跑第三方地图，后者另检查课程删减、重排、固定顺序、编号变化和反例轨迹。原课程、求解器源码、编译器与初次实验的记录在 `dist/goodboy-0.4.3-offline-lab.tar.gz` 内。第三方原始数据和许可证见 [Google 数据说明](tests/transfer43/google/README.md)。这是独立研究包，不改变已发布版本。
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
