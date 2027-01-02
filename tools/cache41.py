"""Isolate eager fetching of the possible eviction links. No changes to installed code."""
from pathlib import Path
from statistics import median
import argparse
import csv

ROOT = Path(__file__).resolve().parents[1]
ORIG = (ROOT/'stdlib/objects.c').read_text()
START = ORIG.index('        U victim = cache->size')
END = ORIG.index('    }\n    slot->value = hit', START)
BRANCH = """        if (cache->size == cache->capacitySIZE_TEST) {
            LruSlot *slots = cache->slots;
            U root = cache->root, first = slots[root].newer;
            U following = slots[first].newer;
            U left = present ? slot->older : root;
            U right = present ? slot->newer : following;
            U evict = present ? 0 : first;
            FETCH_BEFORE
            slots[left].newer = right;
            slots[right].older = left;
            slots[evict].newer = 0;
            FETCH_AFTER
            slots[last].newer = key + 1;
            slot->older = last;
            slot->newer = root;
            slots[root].older = key + 1;
        } else {
            if (present) lru_remove(cache, slot);
            else if (cache->size == cache->capacity)
                lru_remove(cache, &cache->slots[cache->slots[cache->root].newer]);
            lru_append(cache, key + 1);
        }
"""
FETCH = 'U last = slots[root].older;'


def candidate(early):
    code = (BRANCH.replace('SIZE_TEST', ' && cache->capacity > 1' if early else '')
            .replace('FETCH_BEFORE', FETCH if early else '')
            .replace('FETCH_AFTER', '' if early else 'U last = slots[root].older;'))
    return ORIG[:START]+code.replace('            \n','')+ORIG[END:]


def export(out):
    out.mkdir(exist_ok=False)
    together = ORIG
    for flag, name, label in [(0,'late','cache3_tail'),(1,'early','cache3_zero')]:
        text=candidate(flag)
        (out/(name+'.c')).write_text(text)
        together+='\nU '+label+'('+text.split('U lru_read_or_fill(',1)[1]
    (out/'combined.c').write_text(together)
    body=(ROOT/'tools/cache3.c').read_text().replace('seed=0xc038df1u','seed=0xfed715b1u')
    body=body.replace('return run(p, seed, cache3_recent);','return run(p, seed, lru_read_or_fill);')
    (out/'trace.c').write_text(body.replace('recent_ns,tail_ns,zero_ns','current_ns,late_ns,early_ns'))


def report(path):
    with path.open() as f:
        results=list(csv.DictReader(f))
    for group in dict.fromkeys(r['pattern'] for r in results):
        samples = [r for r in results if r['pattern']==group]
        ratios = [median(float(r['current_ns'])/float(r[mode+'_ns']) for r in samples)
                  for mode in ('late','early')]
        print(f'{group:16s} late {ratios[0]:.3f}x early {ratios[1]:.3f}x')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--export',type=Path)
    mode.add_argument('--read',type=Path)
    opts=p.parse_args()
    if opts.export: export(opts.export)
    else: report(opts.read)
