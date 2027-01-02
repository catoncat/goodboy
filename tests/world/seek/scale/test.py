"""Compile and measure one fresh process per row. All temporary files stay here."""
import os
import sys
import tempfile
from pathlib import Path

compiler = os.path.abspath(sys.argv[1])
os.chdir(Path(__file__).resolve().parent)
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
mib = 1024 * 1024
total = 0.0
peak = 0

def run(*args, expect_error=False):
    global total, peak
    command = list(map(str, args))
    with tempfile.TemporaryFile(dir=tmp) as output:
        actions = [(os.POSIX_SPAWN_DUP2, output.fileno(), fd) for fd in (1, 2)]
        pid = os.posix_spawn(command[0], command, env, file_actions=actions)
        _, status, usage = os.wait4(pid, 0)
        output.seek(0)
        message = output.read().decode().strip()
    rss = usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
    cpu = usage.ru_utime + usage.ru_stime
    total += cpu
    peak = max(peak, rss)
    if total > 12 or rss > 160 * mib:
        raise RuntimeError('resource stop')
    if expect_error:
        assert os.WIFEXITED(status) and status and 'world address space exhausted' in message, message
    elif status:
        raise RuntimeError(message or str(status))
    return message, rss, cpu

def source(name, text):
    path = tmp / (name + '.boy')
    path.write_text(text)
    return path

def release(name, text):
    exe = tmp / name
    run(compiler, 'release', exe, source(name, text))
    return exe

def measure(exe, kind, size, ticks):
    message, rss, cpu = run(exe, ticks, int(kind == 'settle'))
    us, trials, retries, commits = map(int, message.split())
    visits = size * ticks
    if kind in ('guard', 'idle'):
        assert (commits, retries, trials) == (0, 0, visits if kind == 'idle' else 0)
    elif kind == 'advance':
        assert ticks == 1 and (commits, retries, trials) == (size // 2, 0, size * 6)
    else:
        # Every odd tick has six extensions per initial or refreshed send.
        # On even ticks the first neighbor is the paired peer for every row.
        odd = (ticks + 1) // 2
        assert (commits, retries, trials) == (visits, size // 2 * odd, size * (9 * odd + ticks // 2))
    print(kind, size, ticks, us, f'{1000*us/visits:.1f}', rss, trials, retries, commits,
          f'{cpu:.6f}', sep=',', flush=True)

def test():
    boundary = Path('limit.boy').read_text()
    # Independent bound for a signed 31-bit cell count, N*N + 2*N.
    assert 46339**2 + 2*46339 < 2**31 <= 46340**2 + 2*46340
    run(compiler, 'check', source('inside', boundary.replace('46340', '46339')))
    run(compiler, 'check', 'limit.boy', expect_error=True)
    run(compiler, 'check', source('scalar', boundary.replace('edge receipt', 'shared receipt')))
    print('mode,actors,ticks,loop_us,ns_per_actor_tick,peak_rss_bytes,extensions,retries,commits,process_cpu_s')
    idle = Path('idle.boy').read_text()
    guarded = idle[:idle.index('    seek')] + '    when inbox[self] > 0u { again; }\n' + idle[idle.index('}\nfn main'):]
    for kind, code in [('guard', guarded), ('idle', idle)]:
        for size, counts in [(2, (1000, 100000, 2000000)), (1000, (100, 2000))]:
            exe = release(kind, code.replace('Quiet(2u)', f'Quiet({size}u)'))
            for ticks in counts:
                measure(exe, kind, size, ticks)
    relay = Path('relay.boy').read_text()
    for size, counts in [(4, (8, 1024, 100000)), (1000, (8, 64, 512))]:
        exe = release('relay', relay.replace('Links(4u)', f'Links({size}u)').replace('size = 4u', f'size = {size}u'))
        measure(exe, 'advance', size, 1)
        for ticks in counts:
            measure(exe, 'settle', size, ticks)

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    env.update(TMPDIR=directory, CLANG_MODULE_CACHE_PATH=directory + '/modules')
    test()
print(f'PASS. Child CPU {total:.3f}s including builds. Largest child RSS {peak} bytes.', file=sys.stderr)
