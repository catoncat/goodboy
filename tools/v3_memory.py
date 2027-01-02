"""Measure the packaged stream example from a small parent on Linux."""
import argparse
from pathlib import Path
import runpy
import subprocess
import tempfile

# wait4 can include the RSS of the Python process that launched the program.
# Fork from a minimal C program after exec, preserving the child's stdin/out.
PARENT = r"""
#define _GNU_SOURCE
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <stdio.h>
int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int pid = fork();
    if (pid < 0) return 1;
    if (pid == 0) { execv(argv[1], argv+1); _exit(127); }
    struct rusage u;
    int status;
    if (wait4(pid, &status, 0, &u)!=pid || !WIFEXITED(status) || WEXITSTATUS(status)) return 1;
    fprintf(stderr, "%ld\n", u.ru_maxrss);
    return 0;
}
"""

def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('compiler', type=Path)
    args.add_argument('test', type=Path)
    opt=args.parse_args()
    test=runpy.run_path(str(opt.test))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source,app,parent=(root/n for n in ('regions.boy','app','parent'))
        source.write_text(test['SOURCE'])
        subprocess.run(['cc','-O2','-Wall','-Werror','-x','c','-','-o',parent],
                       input=PARENT.encode(),check=True)
        subprocess.run([opt.compiler,'release',app,source],check=True)
        def peak(mode,widths):
            with tempfile.TemporaryFile() as data:
                for width in widths:
                    data.write(b'x'*width+b'\n')
                data.seek(0)
                result=subprocess.run([parent,app,mode,str(len(widths))],stdin=data,
                                      capture_output=True,timeout=20,check=True)
            expected=b'' if mode=='void' else f'{sum(widths)}\n'.encode()
            if result.stdout!=expected: raise ValueError((mode, result.stdout))
            return int(result.stderr)
        widths=[4095]*2048
        growing=[65537+16*i for i in range(126)]
        for i in range(3):
            base=peak('direct',widths[:1])
            retained=peak('retain',widths)
            streams={m:peak(m,widths) for m in test['STREAMS']}
            streams['growing']=peak('direct',growing)
            print(f'peak KiB: baseline={base} retained={retained}',
                  *(f'{k}={v}' for k,v in streams.items()))
            if retained-base<4096 or max(streams.values())-base>=(retained-base)*3//4:
                raise SystemExit('no clear separation of streaming and retained memory')
if __name__=='__main__':
    main()
