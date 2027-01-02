"""Prepare a new private CompilerBench rehearsal from a trusted local checkout."""
import argparse
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    src,dst = args.upstream.resolve(),args.output.resolve()
    if dst.exists() or dst.is_relative_to(src) or not (src/'engine/filetypes.py').is_file():
        p.error('use a trusted upstream root and a new directory outside it')
    if (src/'fighters/goodboy').exists():
        p.error('use a clean checkout without the fighter')
    rules = (src/'engine/filetypes.py').read_text()
    anchor = 'for end in (".c", ".h", ".go",'
    if rules.count(anchor)!=1 or '".boy"' in rules:
        p.error('review upstream file types before enabling .boy')
    shutil.copytree(src,dst,ignore=shutil.ignore_patterns('.git','node_modules','__pycache__','.DS_Store'))
    shutil.copytree(ROOT/'fighters/goodboy',dst/'fighters/goodboy',ignore=shutil.ignore_patterns('build','.DS_Store'))
    (dst/'engine/filetypes.py').write_text(rules.replace(anchor,'for end in (".boy", ".c", ".h", ".go",'))
    print(f'Run python3 arena.py ci in {dst} to generate the local workflow.')

if __name__=='__main__':
    main()
