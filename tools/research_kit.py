"""Package private sources and measurement records independently of the install kit."""
import gzip
import hashlib
import io
import os
from pathlib import Path
import tarfile
import tempfile

from bundle import NAME, ROOT

def sources():
    paths = [ROOT / name for name in ('README.md','GUIDE.md','LANGUAGE.md','METHODS.md','COMMANDS.md','DISCOVERY.md','RESEARCH.md',
                                      'CONTRIBUTING.md','logo.svg','Makefile','.gitignore')]
    for directory in 'compiler design evidence examples fighters packaging runtime stdlib tests tools'.split():
        for path in (ROOT / directory).rglob('*'):
            if '__pycache__' in path.parts or path.name == '.DS_Store':
                continue
            if path.is_symlink():
                raise ValueError(f'unexpected link {path}')
            if path.is_file():
                paths.append(path)
    kit=ROOT/'dist'/f'{NAME}.tar.gz'
    paths.extend([kit,kit.with_suffix('.gz.sha256')])
    return sorted(paths)

def main():
    dst=ROOT/'dist'
    name=f'{NAME}-research'
    path=dst/f'{name}.tar.gz'
    with tempfile.TemporaryDirectory(dir=dst) as tmp:
        stage=Path(tmp)/path.name
        with stage.open('wb') as raw,gzip.GzipFile(fileobj=raw,filename='',mode='wb',mtime=0) as g:
            with tarfile.open(fileobj=g,mode='w|',format=tarfile.PAX_FORMAT) as archive:
                for source in sources():
                    data=source.read_bytes()
                    member=tarfile.TarInfo(f'{name}/{source.relative_to(ROOT)}')
                    member.mode=0o755 if source.stat().st_mode & 0o111 else 0o644
                    member.size=len(data)
                    archive.addfile(member,io.BytesIO(data))
        os.replace(stage,path)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix('.gz.sha256').write_text(f'{digest}  {path.name}\n')
    print(digest,path.relative_to(ROOT))

if __name__=='__main__':
    main()
