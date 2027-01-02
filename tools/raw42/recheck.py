"""Untimed permutation audit. Run with python3 -B tools/raw42/recheck.py.

Each call starts with an invalid ID in every output slot. Regenerate one
case at a time from the recorded sources and seeds. No selector is refit.
"""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import tempfile

import blind
import evolve
import forge
import sealed
from lab import ACTIONS, Batch, HERE, L, P, ROOT, U, data, source_digest

EVIDENCE = ROOT / 'evidence' / 'v42'
RAW = r"""
#include "probe.c"
void check_once(const uint32_t *keys, uint32_t n, uint32_t *ids, unsigned rev,
                unsigned fixed, unsigned kind, unsigned a, unsigned b,
                const uint32_t *c, uint64_t cut, unsigned inv) {
    family=kind; left=a; right=b; program=c; threshold=cut; flip=inv;
    rc_order(keys,n,ids,rev,fixed);
}
"""
SCATTER = r"""
void check_once(const uint32_t *keys, uint32_t n, uint32_t *ids, unsigned rev,
                unsigned fixed) {
    mode=fixed;
    rc_order(keys,n,ids,rev,RC_ORDER_AUTO);
}
"""

# Keep the two large arrays in C. Reconstruct every key on demand, and mark
# returned indices with one bit each. The radix scratch is freed before the
# next invocation. Mask 0x3fffff exercises all eleven bits of the carried digit.
BOUNDARY = r"""
static uint32_t key(uint32_t i, uint32_t n, uint32_t mask) {
    if (i < 2) return 0;
    if (i >= n-2) return mask;
    return ((i & 0x1ffffu) * 0xa511e9b3u) & mask;
}
static int check_limit(uint32_t n) {
    uint32_t *a=table(n+2), *b=table(n+2), *keys=a+1, *ids=b+1;
    uint32_t *seen=table((n+31)/32);
    const uint32_t guard=0x85c7234fu;
    for (unsigned passes=2; passes<=3; ++passes) {
        uint32_t mask=passes==2 ? 0x3fffffu : UINT32_MAX;
        for (uint32_t i=0; i<n; ++i) keys[i]=key(i,n,mask);
        for (mode=3; mode<=6; mode+=3) {
            GBRoute route=gb_route(mask,mode==6);
            if (!gb_valid(route,mask) || route.count!=passes) return 1;
            for (unsigned rev=0; rev<=1; ++rev) {
                a[0]=a[n+1]=b[0]=b[n+1]=guard;
                memset(ids,0xff,n*sizeof *ids);
                memset(seen,0,((n+31)/32)*sizeof *seen);
                rc_order(keys,n,ids,rev,RC_ORDER_AUTO);
                if (a[0]!=guard || a[n+1]!=guard || b[0]!=guard || b[n+1]!=guard)
                    return 2;
                for (uint32_t i=0; i<n; ++i) {
                    uint32_t id=ids[i];
                    if (keys[i]!=key(i,n,mask)) return 3;
                    if (id>=n) return 4;
                    uint32_t bit=1u<<(id&31);
                    if (seen[id>>5]&bit) return 5;
                    seen[id>>5]|=bit;
                    if (i) {
                        uint32_t prior=ids[i-1];
                        if (keys[prior]>keys[id]) return 6;
                        if (keys[prior]==keys[id] && (rev ? prior<=id : prior>=id))
                            return 7;
                    }
                }
            }
        }
    }
    free(a); free(b); free(seen);
    return 0;
}
int main(void) {
    for (uint32_t n=(1u<<21)-1; n<=(1u<<21)+1; ++n) {
        int err=check_limit(n);
        if (err) {
            fprintf(stderr,"carry check failed n=%u mode=%u error=%d\n",n,mode,err);
            return err;
        }
        printf("carry n=%u, 2/3 passes x fixed/synthesized x both tie orders passed\n",n);
    }
    return 0;
}
"""


def build(folder, name, source, executable=False):
    src = folder / (name + '.c')
    obj = folder / (name if executable else name + '.so')
    src.write_text(source)
    flags = [] if executable else ['-fPIC', '-shared']
    subprocess.run(['cc', '-std=c11', '-O3', '-Wall', '-Werror', '-I', HERE,
                    '-I', ROOT/'runtime', *flags, src, '-o', obj], check=True)
    if executable:
        subprocess.run([obj], check=True)
        return
    lib = C.CDLL(str(obj))
    lib.check_once.argtypes = [P, U, P, U, U] + ([U, U, U, P, L, U] if name=='raw' else [])
    lib.check_once.restype = None
    return lib


def check_array(fn, batch, agents, task=None):
    original = bytes(batch.keys)
    for label, agent in agents.items():
        args = [batch.keys, batch.n, batch.out, batch.rev, agent.get('fixed', 0)]
        if task is not None:
            args.extend([agent.get('kind', 0), *ACTIONS[task], (U*56)(*agent.get('code', [])),
                         agent.get('cut', 0), agent.get('flip', 0)])
        C.memset(batch.out, 0xff, C.sizeof(batch.out))
        fn(*args)
        if bytes(batch.keys) != original:
            raise ValueError((batch.name, label, 'modified input'))
        if bytes(batch.out) != batch.reference:
            raise ValueError((batch.name, label, 'wrong or incomplete permutation'))


def series(fn, title, inputs, record, agents, task=None):
    count = 0
    for (tag, keys, rev), metadata in zip(inputs, record['cases'], strict=True):
        b = Batch(tag, keys, rev)
        assert metadata == [tag, b.n, b.w, rev], (title, tag)
        check_array(fn, b, agents, task)
        count += 1
    print(f'{title}: {count} cases x {len(agents)} implementations passed', flush=True)


class ForgeChecks:
    """Use forge.checks' original inputs without entering its timing loop."""
    def __init__(self, lib):
        self.fn = lib.check_once
        self.show = lib.show
        self.show.argtypes = [U, P]
        self.show.restype = U

    def probe(self, keys, n, out, rev, mode, *unused):
        assert n == 0
        self.fn(keys, n, out, rev, mode)

    def measure(self, task, batches, agents, rounds, rng):
        assert rounds == 1
        for b in batches:
            # Preserve the two shuffles consumed by the original warmup and trial.
            order = list(agents)
            rng.shuffle(order)
            rng.shuffle(order)
            check_array(self.fn, b, agents)


def read(label):
    return json.loads((EVIDENCE / (label+'.json')).read_bytes())


def digest(label):
    return source_digest(EVIDENCE / (label+'.json'))


def raw_checks(lib):
    first, frozen, other, test = map(read, ['raw-first','raw-freeze','raw-transfer','raw-blind'])
    for rec in (frozen, other):
        evolve.check_source(rec)
    assert frozen['previous'] == digest('raw-first')
    assert other['previous'] == test['freeze'] == digest('raw-freeze')
    assert test['transfer'] == digest('raw-transfer')
    assert test['blind'] == source_digest(HERE/'blind.py')
    assert test['seed'] == int(test['transfer'][:16], 16)
    for task in range(3):
        row = (frozen if task < 2 else other)['results'][str(task)]
        agents = evolve.variants(row, task)
        assert set(agents) == set(test['results'][str(task)]['ns'])
        if task < 2:
            # The first two searches were retained verbatim in the freeze.
            for label in ('named', 'raw'):
                old = first['results'][task][label]['winner']
                assert all(old[k] == agents[label][k] for k in ('kind','cut','flip','right','code'))
        series(lib.check_once, f'raw {task} train', data(task%2, 31007+task),
               row['train'], agents, task)
        seed = test['seed']+task
        inputs = blind.cases(task, seed) if task < 2 else blind.transfer(seed)
        series(lib.check_once, f'raw {task} blind', inputs, test['results'][str(task)], agents, task)
    shift = read('raw-shift')
    assert shift['freeze'] == test['freeze']
    inputs = ((hex(base), [base+10000+6*((i*97)%24576) for i in range(24576)], 0)
              for base in (0, 0xc0000000))
    series(lib.check_once, 'translated keys', inputs, shift,
           evolve.variants(frozen['results']['0'], 0), 0)


def forge_checks(lib):
    frozen, test = read('forge-freeze'), read('forge-test')
    for rec in (frozen, test):
        evolve.check_source(rec)
    assert test['freeze'] == digest('forge-freeze')
    assert test['holdout'] == source_digest(HERE/'sealed.py')
    assert test['choice'] == frozen['choice']
    verified = forge.checks(ForgeChecks(lib))
    assert verified == frozen['checked']
    print('forge original checks', verified, flush=True)
    series(lib.check_once, 'forge train', data(1, 31008), frozen['measurement'], forge.agents())
    series(lib.check_once, 'forge blind', sealed.cases(int(test['freeze'][:16], 16)),
           test['measurement'], forge.agents())


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    os.nice(max(0, 15-os.nice(0)))
    print('Untimed audit, reset IDs to UINT32_MAX before each call and verify unchanged keys', flush=True)
    order = forge.generate()
    assert order.endswith(forge.WRAPPER)
    order = order.removesuffix(forge.WRAPPER)
    show = forge.WRAPPER[forge.WRAPPER.index('unsigned show('):]
    with tempfile.TemporaryDirectory(prefix='gb-recheck-') as tmp:
        folder = Path(tmp)
        raw_checks(build(folder, 'raw', RAW))
        forge_checks(build(folder, 'forge', order+SCATTER+show))
        build(folder, 'boundary', order+BOUNDARY, executable=True)
    print('All frozen source fingerprints and permutation checks passed.')


if __name__ == '__main__':
    main()
