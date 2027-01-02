"""Time six static controllers with the same EOF input and a new process per call.

wall_ns ends at first ask/done (or exit for a silent refusal), first_ns at
the first complete output line, exit_ns after wait. cpu_ns is whole child
user + system CPU through exit. No compilation, warm-ups or Python CPU in it.
"""
import argparse
from collections import Counter, defaultdict
import csv
from contextlib import ExitStack
from pathlib import Path
import signal
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns as clock

from evaluate import FIRST, SECOND, F, groups
import statistics
import resource
from math import ceil


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def stats(times):
    values = sorted(t / 1e6 for t in times)
    return statistics.median(values), values[ceil(.9 * len(values)) - 1], sum(values)
from train import G, run

METHODS = ('original', 'fixed0', 'fixed15', 'fixed16', 'course92', 'shuffled92')
TIMES = ('wall', 'cpu', 'first', 'exit')


def compile_family(folder, model, course):
    apps = []
    for name in METHODS:
        exe = folder/name
        opts = []
        if name != 'original':
            memory = folder/(name + '.mem')
            if name.startswith('fixed'):
                value = ('9399' if 'course93' in METHODS else '9199') + name[5:].zfill(2) + '9900'*6
            else:
                value = (course/(name[:-2]+'.mem')).read_text().strip()
                if len(value) != 30 or not value.startswith(name[-2:]) or not value.isdigit():
                    raise ValueError(f'expected a compatible memory for {name}')
            memory.write_text(value+'\n')
            opts = ['--memory', memory]
        run(G, 'controller', *opts, exe, model)
        apps.append(exe)
    return apps


def alarm_handler(*_):
    raise TimeoutError('controller exceeded 30 seconds')


def measure(exe, argv):
    first = answer = None
    lines = []
    signal.alarm(30)
    try:
        before = cpu()
        start = clock()
        with sp.Popen([exe, *argv], stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.DEVNULL) as p:
            try:
                for line in p.stdout:
                    now = clock()
                    if first is None:
                        first = now
                    if answer is None and (line.startswith(b'ask ') or line == b'done\n'):
                        answer = now
                    lines.append(line)
                status = p.wait()
                end = clock()
                cost = round((cpu() - before)*1e9)
            except BaseException:
                p.kill()
                raise
    finally:
        signal.alarm(0)
    if not ((status == 0 and lines and lines[-1] == b'done\n') or
            (status == 2 and lines and lines[-1].startswith(b'ask ')) or
            (status in (3, 4) and not lines)):
        raise RuntimeError((exe, argv, status, lines[-2:]))
    return (status, b''.join(lines)), ((answer or end)-start, cost, (first or end)-start, end-start)


def family(folder, name, model, cases, args, raw):
    if args.limit:
        cases = cases[:args.limit]
    if not cases:
        raise ValueError(f'empty family {name}')
    apps = compile_family(folder, model, args.course)
    warm = [measure(app, cases[0])[0] for app in apps]
    if len(set(warm)) != 1:
        raise RuntimeError((name, 'warmup mismatch', warm))
    refs = {0: warm[0]}
    rows = defaultdict(list)
    n = len(apps)
    for r in range(args.rounds):
        for i, argv in enumerate(cases):
            for slot in range(n):
                k = (r + i + slot) % n
                result, timings = measure(apps[k], argv)
                ref = refs.setdefault(i, result)
                if result != ref:
                    raise RuntimeError((name, i, METHODS[k], 'exit or stdout mismatch', result, ref))
                rows[METHODS[k]].append(timings)
                raw.writerow((name, i, r+1, slot+1, METHODS[k], result[0], *timings))
    print(name, 'matching exit and stdout, cases by exit:',
          dict(sorted(Counter(p[0] for p in refs.values()).items())), file=sys.stderr, flush=True)
    return rows


def summarize(name, rows, out):
    for method in METHODS:
        numbers = [f'{value:.5f}' for ts in zip(*rows[method]) for value in stats(ts)]
        out.writerow((name, method, len(rows[method]), *numbers))


def main():
    global METHODS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path, help='new TSV of every timed run')
    parser.add_argument('--summary', type=Path, help='new summary TSV, default stdout')
    parser.add_argument('--final', action='store_true')
    parser.add_argument('--confirm', action='store_true')
    parser.add_argument('--course', type=Path, default=F/'revised')
    parser.add_argument('--rounds', type=int, default=6, help='use multiples of 6 for balanced slots')
    parser.add_argument('--family', action='append', help='restrict to a named family, repeatable')
    parser.add_argument('--limit', type=int, help='smoke test only, first N cases per family')
    args = parser.parse_args()
    folder, names = ('confirm', SECOND) if args.confirm else ('first', FIRST)
    if args.final:
        folder, names = 'final', tuple('final'+str(i) for i in range(1,5))
        METHODS = ('original', 'fixed0', 'fixed15', 'fixed21', 'course93', 'shuffled93')
        if args.course == F/'revised':
            args.course = F/'final'
    if args.family:
        if set(args.family)-set(names):
            parser.error(f'choose a family in {names}')
        names = [n for n in names if n in args.family]
    if args.rounds < 1 or (args.limit is not None and args.limit < 1):
        parser.error('rounds and limit must be positive')
    signal.signal(signal.SIGALRM, alarm_handler)
    with ExitStack() as stack:
        dest = stack.enter_context(args.raw.open('x', newline=''))
        report = stack.enter_context(args.summary.open('x', newline='')) if args.summary else sys.stdout
        raw = csv.writer(dest, delimiter='\t', lineterminator='\n')
        out = csv.writer(report, delimiter='\t', lineterminator='\n')
        raw.writerow(('family','index','round','slot','method','exit',*(t+'_ns' for t in TIMES)))
        out.writerow(('family','method','samples',*(t+'_'+s+'_ms' for t in TIMES for s in ('median','p90','total'))))
        all_rows = defaultdict(list)
        for name, model, cases in groups(folder, names):
            with tempfile.TemporaryDirectory(prefix='gb-clock-') as tmp:
                rows = family(Path(tmp), name, model, cases, args, raw)
            summarize(name, rows, out)
            dest.flush()
            report.flush()
            for method in METHODS:
                all_rows[method].extend(rows[method])
        summarize('all', all_rows, out)


if __name__ == '__main__':
    main()
