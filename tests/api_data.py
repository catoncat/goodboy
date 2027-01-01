"""Check the Goodboy data API in development and release builds."""
import argparse
from pathlib import Path
import subprocess
import tempfile

CLIENT = r'''
fn main() {
    if argc() > 0u {
        let mode = arg(0u);
        if mode == "map" { let a = new ShortCounts[1u]; print(show(count_size(a[0u]))); }
        if mode == "queue" { let a = new WindowQueue[1u]; print(show(queue_size(a[0u]))); }
        if mode == "cache" { let a = new LruCache[1u]; lru_put(a[0u], 0u, 0u, 0u); }
        if mode == "index" { print(count_key(short_counts(0u), 0u)); }
        if mode == "zero" { count_add(short_counts(0u), "a\0b"); }
        if mode == "long" { count_add(short_counts(0u), "12345678"); }
        if mode == "full" {
            var key = short_key();
            each i in 8u { key = key_append(key, 49u); }
        }
        if mode == "byte" { let key = key_append(short_key(), 256u); }
        if mode == "nul" { let key = key_append(short_key(), 0u); }
        if mode == "priority" { queue_push(window_queue(2u, 1u), 3u, 1u); }
        if mode == "empty" { print(show(queue_take(window_queue(1u, 0u)))); }
        if mode == "capacity" { let cache = lru_cache(0u, 1u, 0u); }
        if mode == "bounds" { lru_put(lru_cache(1u, 2u, 0u), 2u, 1u, 1u); }
        return;
    }
    let counts = short_counts(0u);
    if len(count_lexical(counts)) != 0u { panic("empty map"); }
    count_add(counts, slice("XYalphaZ", 2u, 7u));
    let old = count_key(counts, 0u);
    let keys = new ShortKey[2u];
    count_insert(counts, keys[1u]);
    var key = short_key();
    each i in 7u { key = key_append(key, 255u - i); }
    count_insert(counts, key);
    count_add(counts, count_key(counts, 2u));
    let names = count_lexical(counts);
    each i in 128u { count_add(counts, show(i)); }
    count_add(counts, "alpha");
    if count_size(counts) != 131u || old != "alpha" || count_at(counts, 0u) != 2u ||
       count_key(counts, names[0u]) != "" || names[1u] != 0u || names[2u] != 2u ||
       count_at(counts, 2u) != 2u || count_key(counts, 2u)[6u] != 249u ||
       count_hash(counts, 2u) != fnv1a(count_key(counts, 2u)) { panic("counter growth"); }
    let q = window_queue(3u, 1u);
    queue_push(q, 3u, 9u);
    queue_push(q, 1u, 5u);
    if queue_take(q) != 5u || queue_priority(q) != 1u { panic("queue order"); }
    queue_push(q, 4u, 7u);
    if queue_take(q) != 9u || queue_take(q) != 7u || queue_priority(q) != 4u ||
       queue_size(q) != 0u { panic("queue wrapping"); }
    let cache = lru_cache(2u, 4u, 4u);
    lru_put(cache, 1u, 17u, 1u);
    lru_put(cache, 2u, 13u, 2u);
    if lru_get(cache, 1u, 3u, 9u) != 17u || lru_fill(cache, 3u, 41u, 4u, 0u) != 0u ||
       lru_get(cache, 2u, 4u, 9u) != 9u || lru_fill(cache, 1u, 37u, 5u, 0u) != 0u ||
       lru_fill(cache, 1u, 53u, 6u, 0u) != 37u { panic("eviction or expiry"); }
    print("ok");
}
'''
ERRORS = {
    'map': 'uninitialized ShortCounts', 'queue': 'uninitialized WindowQueue',
    'cache': 'uninitialized LruCache', 'index': 'index out of bounds', 'zero': 'zero byte',
    'long': 'counter key too long', 'full': 'counter key too long', 'byte': 'invalid short key',
    'nul': 'invalid short key', 'priority': 'outside queue window', 'empty': 'empty priority queue',
    'capacity': 'invalid cache size', 'bounds': 'cache key out of bounds',
}


def exercise(cc, tmp):
    source, app = tmp/'client.boy', tmp/'client'
    source.write_text(CLIENT)
    for mode in ('build', 'release'):
        subprocess.run([cc, mode, app, source], check=True, timeout=60)
        if subprocess.check_output([app], text=True, timeout=10) != 'ok\n':
            raise AssertionError(mode)
        for name, error in ERRORS.items():
            result = subprocess.run([app, name], capture_output=True, text=True, timeout=10)
            if result.returncode != 2 or error not in result.stderr:
                raise AssertionError((mode, name, result))
        print(f'{mode}: collection client and {len(ERRORS)} runtime traps passed')
    for expr in ('count_size(short_key())', 'queue_size(short_counts(0u))',
                 'lru_get(1u, 2u, 3u, 4u)', 'key_append(short_key(), 65)'):
        source.write_text('fn main() { if false { let x = ' + expr + '; } }\n')
        result = subprocess.run([cc, 'check', source], text=True, capture_output=True, timeout=10)
        if result.returncode == 0 or 'expected' not in result.stderr:
            raise AssertionError((expr, result))
    print('4 type errors rejected before execution')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[1]/'build/goodboy')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        exercise(args.compiler.resolve(), Path(tmp))
