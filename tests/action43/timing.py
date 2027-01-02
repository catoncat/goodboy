"""End-to-end costs for binding a public correction at build time or at launch."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from time import perf_counter_ns

GB = Path('build/goodboy')
SOURCE = Path('examples/printshop.boy')
CASES = [((), '', 'do universal-press\ndone\n', 0),
         (('2',), 'wide\n', 'ask read-roll\ndo wide-press\ndone\n', 0),
         (('2',), 'narrow\n', 'ask read-roll\ndo narrow-press\ndone\n', 0),
         (('2', '4'), '', '', 3)]

def timed(*args, reply='', result=0, output=''):
    start = perf_counter_ns()
    p = run(args, input=reply, text=True, capture_output=True, timeout=30)
    elapsed = (perf_counter_ns()-start)/1e6
    if (p.returncode, p.stdout) != (result, output):
        raise AssertionError((args, p.returncode, p.stdout, p.stderr))
    return round(elapsed, 3)

with TemporaryDirectory() as work:
    d = Path(work)
    ctl = d/'shop'
    print('controller build_ms', timed(GB, 'controller', ctl, SOURCE), 'bytes', ctl.stat().st_size)
    print('controller first_ms', timed(ctl, output=CASES[0][2]))
    # Rotate order. Each execution is a fresh process, no saved policy.
    samples = [[] for _ in CASES]
    for j in range(7):
        for k in range(len(CASES)):
            index = (j+k)%len(CASES)
            args, reply, out, rc = CASES[index]
            samples[index].append(timed(ctl,*args,reply=reply,result=rc,output=out))
    for k, group in enumerate(samples):
        print('controller', k, 'median_ms', sorted(group)[3], 'warm_ms', *group)
    # No human response time. Include compilation and first launch separately.
    for k in (0,1,3):
        args, reply, out, rc = CASES[k]
        code, exe = d/f'task{k}.boy', d/f'task{k}'
        elapsed = timed(GB, 'plan', code, SOURCE, '--', *args, result=rc)
        if rc:
            assert not code.exists()
            print('plan', k, 'no policy, search_ms', elapsed)
        else:
            print('plan', k, 'search_and_emit_ms', elapsed, 'release_ms',
                  timed(GB, 'release', exe, code), 'first_ms',
                  timed(exe, reply=reply, output=out), 'bytes', exe.stat().st_size)
