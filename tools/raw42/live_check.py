"""Untimed sanitizer audit of generated live producers and stable permutations.

Run python3 -B tools/raw42/live_check.py. Only temporary translation units
and headers are compiled. Inputs and independent oracles stream to the child.
"""
from array import array
import json
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

import live
import unseen
from lab import HERE, ROOT, source_digest

EVIDENCE = ROOT / 'evidence' / 'v42'
MASK = (1 << 32) - 1
DOMAIN = MASK + 1

# Count only the producer's own histogram and calls into ordinary ordering.
# The separately compiled solver is unaware of these two observers.
DRIVER = r"""
#include "order.h"
#include <stdlib.h>
static unsigned calls, plain;
static size_t cells;
static void *observed_alloc(size_t n, size_t bytes) {
    ++calls;
    cells=n;
    return calloc(n,bytes);
}
static void observed_order(const uint32_t *k,uint32_t n,uint32_t *p,uint32_t r,uint32_t policy) {
    ++plain;
    rc_order(k,n,p,r,policy);
}
#define calloc observed_alloc
#define rc_order observed_order
#include "proven_rank.h"
#undef calloc

int DRIVER(const uint32_t *encoded,uint32_t *keys,uint32_t *ids,uint32_t n,
           uint64_t width,uint32_t rev,uint32_t seed,uint32_t end,
           uint32_t expected_cells,unsigned active) {
    uint32_t evaluated[5]={0},next=0,state=seed;
    calls=plain=0;
    cells=0;
    RC_PROVEN_RANK_WITH((evaluated[0]++,keys),(evaluated[1]++,ids),
                        (evaluated[2]++,n),(evaluated[3]++,width),
                        (evaluated[4]++,rev),i,x,
        if (i!=next++) abort();
        state=(state^i)*1664525u+1013904223u;
        x=encoded[i]^state;
    );
    for (unsigned i=0; i<5; ++i) if (evaluated[i]!=1) return 1;
    if (next!=n || state!=end) return 2;
    if (calls!=(expected_cells!=0) || cells!=expected_cells) return 3;
    if (plain!=(!expected_cells && !active)) return 4;
    return 0;
}
#undef rc_order
"""

# Append to the generated solver so the trace remains private to its own TU.
MAIN = r"""
typedef int Driver(const uint32_t *,uint32_t *,uint32_t *,uint32_t,uint64_t,
                   uint32_t,uint32_t,uint32_t,uint32_t,unsigned);
extern Driver @decl@;
static Driver *const drivers[]={@decl@};
static uint32_t *block(uint32_t n,int input) {
    if (!n) return NULL;
    uint32_t *result=malloc(n*sizeof *result);
    if (!result || (input && fread(result,sizeof *result,n,stdin)!=n)) abort();
    return result;
}
int main(void) {
    uint32_t h[7], cases=0, paths[5]={0};
    uint64_t changes[5]={0},replays[5]={0},inherited[5]={0};
    while (fread(h,sizeof *h,7,stdin)==7) {
        uint32_t n=h[0],path=h[6];
        uint64_t width=h[1]|((uint64_t)h[2]<<32);
        if (path>4) abort();
        ++paths[path]; ++cases;
        uint32_t *encoded=block(n,1), *expected=block(n,1);
        uint32_t *keys=block(n,0), *ids=block(n,0);
        for (unsigned rev=0;rev<2;++rev) {
            uint32_t *want=block(n,1);
            for (unsigned j=0;j<5;++j) {
                for (uint32_t i=0;i<n;++i) { keys[i]=~expected[i]; ids[i]=UINT32_MAX; }
                memset(steps,0,sizeof steps);
                int err=drivers[j](encoded,keys,ids,n,width,rev,h[3],h[4],h[5],path==3);
                if (n && memcmp(keys,expected,n*sizeof *keys)) err=5;
                if (n && memcmp(ids,want,n*sizeof *ids)) err=6;
                if (steps[0]!=(path==3?64:0) || steps[7]!=(path==4?n:0)) err=7;
                if (path==3 && (steps[1]!=(j?64:0) || steps[5]!=(j<2?n:0)
                                || steps[6]<1 || steps[6]>3)) err=8;
                if (err) {
                    fprintf(stderr,"case %u n=%u path=%u how=%u rev=%u error=%d\n",
                            cases,n,path,j+1,rev,err);
                    return err;
                }
                changes[j]+=steps[2]; replays[j]+=steps[3]; inherited[j]+=steps[4];
            }
            free(want);
        }
        free(keys); free(ids); free(encoded); free(expected);
    }
    if (!feof(stdin) || ferror(stdin) || cases!=@cases@) return 9;
    for (unsigned j=0;j<5;++j) {
        if (!paths[j] || !changes[j]) return 10;
        printf("mode %u: %llu plan changes, %llu replayed and %llu inherited digits\n",
               j+1,(unsigned long long)changes[j],(unsigned long long)replays[j],
               (unsigned long long)inherited[j]);
    }
    if (!replays[3] || !inherited[3] || inherited[2] || replays[0]) return 11;
    printf("cases per mode and direction: ordinary %u, fused %u, inward %u, live %u, declined %u\n",
           paths[0],paths[1],paths[2],paths[3],paths[4]);
    printf("%u complete calls matched all keys, all IDs, evaluation counts and final state\n",cases*10);
    return 0;
}
"""


def extra_cases():
    r = Random(0x92cab3)
    for n in (0, 1, 2, 31, 63, 64, 65, 127, 128, 255, 256, 257, 513):
        yield [r.getrandbits(32) for _ in range(n)], 0
        yield [MASK] * n, DOMAIN
        yield [i//3 for i in reversed(range(n))], DOMAIN
        yield [i//3 for i in range(n)], DOMAIN
        yield [r.randrange(7) for _ in range(n)], 7
    for n, w in ((256, 1), (257, 2), (513, 17), (513, 514), (65536, 65536),
                 (65537, 65536), (65537, 65537)):
        yield [r.randrange(w) for _ in range(n)], w
        # Runs of seven alternate between both ends of the proven range.
        yield [w-1 if (i//7) % 2 else 0 for i in range(n)], w
    for n in (256, 257, 1027, 8191):
        for change in (63, 64, 65, n-1):
            # Both late expansion and late failure of a narrow or flat prefix.
            for mask in (0, 31, 0x80000001, 0x7101a040):
                prefix = [0x59124293 ^ (r.getrandbits(32)&mask) for _ in range(change)]
                yield prefix + [MASK ^ x for x in range(n-change)], 0
        # Every record in the middle introduces one more previously fixed bit.
        start = [0x80000000 if i%3 else 0 for i in range(64)]
        more = [1<<k for k in reversed(range(31))]
        yield start + more + [0] * (n-96) + [MASK], DOMAIN
        yield [i if i<n-1 else MASK for i in range(n)], DOMAIN
        yield [65536 if i % 2 else 0 for i in range(n)], 65537
        yield [65535 if i % 2 else 0 for i in range(n)], 65536
    for _ in range(48):
        n = r.randrange(256, 4097)
        mask = r.getrandbits(32) | 0x80000000
        base = r.getrandbits(32)
        keys = [base ^ (r.getrandbits(32)&mask) for _ in range(n)]
        for j in range(r.randrange(1, 7)):
            keys[n-1-j] ^= 1 << r.randrange(32)
        yield keys, DOMAIN


def path(keys, width):
    n = len(keys)
    if n < 256:
        return 0, 0
    known = 0 < width <= 65536
    m = min(n//8, 256) if known else 64
    a = keys[:m]
    mixed = a != sorted(a) and a != sorted(a, reverse=True)
    if known:
        if not mixed or width < 2 or width > n:
            return 0, 0
        paired = 2*sum(x == y for x,y in zip(a, a[1:])) >= m
        return (2 if paired else 1), width*(1+paired)
    span = max(a)-min(a)+1
    return (3 if mixed and span > min(262144,8*n) else 4), 0


def send(pipe, keys, width):
    n = len(keys)
    state = seed = 0x63b2b1c1 ^ n
    encoded = array('I')
    for i, key in enumerate(keys):
        state = ((state ^ i)*1664525+1013904223) & MASK
        encoded.append(state ^ key)
    route, cells = path(keys, width)
    pipe.write(array('I', [n, width&MASK, width>>32, seed, state, cells, route]))
    pipe.write(encoded)
    pipe.write(array('I', keys))
    for indices in (range(n), reversed(range(n))):
        pipe.write(array('I', sorted(indices, key=keys.__getitem__)))


def main():
    os.nice(max(0, 15-os.nice(0)))
    freeze = EVIDENCE/'live-first.json'
    first = json.loads(freeze.read_bytes())
    later = json.loads((EVIDENCE/'live-test.json').read_bytes())
    if (first['source'] != {k:source_digest(HERE/k) for k in live.FILES}
            or later['freeze'] != source_digest(freeze)
            or later['test'] != source_digest(HERE/'unseen.py')):
        raise ValueError('frozen sources or test inputs changed')
    if array('I').itemsize != 4 or len(live.NAMES) != 5:
        raise ValueError('unexpected platform or strategy count')
    count = sum(1 for _ in extra_cases())
    total = len(first['trace']) + len(later['trace']) + count
    print('Clang ASan + UBSan, generated solver and all producer headers, no timings', flush=True)
    print('frozen sources verified, modes 1..5', *live.NAMES, flush=True)
    print('development',len(first['trace']),'unseen',len(later['trace']),'additional',count,
          'cases, both tie directions', flush=True)
    source, headers = live.build()
    with TemporaryDirectory(prefix='gb-live-check-') as tmp:
        root = Path(tmp)
        decl = ','.join('check_'+name for name in live.NAMES)
        solver = root/'order.c'
        solver.write_text('#define GB_TRACE 1\n'+source+MAIN.replace('@decl@',decl).replace('@cases@',str(total)))
        files = [solver]
        for how, name in enumerate(live.NAMES, 1):
            folder = root/name
            folder.mkdir()
            (folder/'proven_rank.h').write_text(headers(how)['proven_rank.h'])
            driver = folder/'driver.c'
            driver.write_text(DRIVER.replace('DRIVER','check_'+name))
            files.append(driver)
        exe = root/'check'
        subprocess.run(['clang','-std=c11','-O1','-Wall','-Werror','-fsanitize=address,undefined',
                        '-fno-omit-frame-pointer','-fno-sanitize-recover=all','-DGOODBOY_VERIFY_PROVEN_RANK',
                        '-I',ROOT/'runtime',*files,'-o',exe], check=True)
        env = dict(os.environ, ASAN_OPTIONS='quarantine_size_mb=8:halt_on_error=1',
                   UBSAN_OPTIONS='halt_on_error=1')
        with subprocess.Popen([exe],stdin=subprocess.PIPE,env=env) as proc:
            with proc.stdin as pipe:
                for batch in (live.development(), unseen.cases(int(later['freeze'][:16], 16))):
                    for _, keys, _ in batch:
                        send(pipe, keys, DOMAIN)
                for keys, width in extra_cases():
                    send(pipe, keys, width)
            if proc.wait():
                raise SystemExit(proc.returncode)


if __name__ == '__main__':
    main()
