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
entries['README.md'] = """# Goodboy · 让程序质疑自己的经验

[研究报告](evidence/invariant43/README.md) · [打开双轴光阑回放](evidence/invariant43/replay.html) · [演示输出](evidence/invariant43/demo.txt)

在本目录执行以下命令。第一条用随包的 Goodboy 源码从头学习和演示，无需 Python。第二条核对两轮封存测试和八轮自动挑战。第三条补充历史消融、语义裁判和旧地图复核。全部离线运行，无需模型。

```sh
sh tests/invariant43/recheck.sh --demo
sh tests/invariant43/recheck.sh
sh tests/invariant43/recheck.sh --all
```

依赖 C 编译器、Make、POSIX shell、tar 和 shasum 或 sha256sum。后两条还需要 Python 3.10 以上标准库。隔离构建时只用一个编译任务，退出后清理临时目录。原 0.4.3-dev 编译器、求解内核、旧课程位于 dist 内冻结包。附带 [Google 公开旧地图与许可](tests/transfer43/google/README.md)。完整材料仅含本次主线研究，愿景对话的行动规划属于独立实验。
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
