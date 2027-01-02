"""Independent raw-key inputs. Generators return fresh lists and take no timings."""
from random import Random


def _bursts(rng, ordered):
    # A scheduled feed stays ordered near every handoff. Between handoffs,
    # a shared retry queue interleaves records from distant parts of the feed.
    out = ordered.copy()
    slots = [i for i in range(len(out)) if 1 <= (i * 256 // len(out)) % 8 <= 6]
    pool = [ordered[i] for i in slots]
    rng.shuffle(pool)
    for i, key in zip(slots, pool):
        out[i] = key
    return out


def _pages(rng, ordered):
    pages = [ordered[j:j+317] for j in range(0, len(ordered), 317)]
    rng.shuffle(pages)
    return [k for page in pages for k in page]


def cases(task, seed):
    if task not in (0, 1):
        raise ValueError(task)
    rng = Random(seed)
    for j in range(3):
        rev = j % 2
        if task == 0:
            n = (25711, 44309, 71633)[j] + rng.randrange(5783)
            width = (81261, 205503, 226753)[j] + rng.randrange(31999)
            # Checkout receipts from multiple stores, keyed by UTC second.
            base = rng.randrange(1600000000, 1900000000)
            receipts = [base + rng.randrange(width) for _ in range(n)]
            receipts[:2] = [base, base + width - 1]
            rng.shuffle(receipts)
            keys = sorted(receipts)
            yield 'receipts', receipts, rev
            yield 'batches', _pages(rng, keys), rev
            yield 'retry', _bursts(rng, keys), rev
            yield 'interlace', [k for s in range(37) for k in keys[s::37]], rev
            yield 'pairing', [keys[~(i//2) if i % 2 else i//2] for i in range(n)], rev
            cycle = [keys[0], keys[-1]] + rng.sample(keys, (121, 997, 4019)[j])
            yield 'replay', [cycle[i % len(cycle)] for i in range(n)], 1-rev
        else:
            n = (6367, 35211, 92833)[j] + rng.randrange(15437)
            bits = (18, 22, 26)[j]
            keys = [rng.getrandbits(bits) for _ in range(n)]
            # A tenant prefix and a local invoice number share a 32-bit ID.
            prefix = (247 << 24) & ~((1 << bits) - 1)
            yield 'namespace', [prefix | k for k in keys], rev
            aligned = [(k << (32-bits)) | 37 for k in keys]
            yield 'aligned', aligned, rev
            yield 'scattered', _pages(rng, sorted(aligned)), rev
            yield 'handoff', _bursts(rng, sorted(aligned)), rev
            yield 'islands', [(k & 0xff0000) << 8 | (k & 1023) for k in keys], 1-rev
            pitch = (1 << (18+j*6)) - 33
            period = (593, 4093, 8291)[j]
            yield 'saw', [(i % period * pitch) & 0xffffffff for i in range(n)], 1-rev


def transfer(seed):
    rng = Random(seed)
    for j, n in enumerate((113, 809, 3559, 13411, 27643, 59021)):
        span = min(258811, n * (2 + j % 5))
        # An edit cursor follows short walks and occasionally jumps to a bookmark.
        pos = rng.randrange(span)
        path = []
        for _ in range(n):
            pos = rng.randrange(span) if rng.randrange(211) == 0 else (pos + rng.randint(-11, 13)) % span
            path.append(pos)
        yield 'scrub', path, j % 2
        # Ranked distances to the closest of several stations in each survey.
        distances = [min(rng.randrange(span) for _ in range(5)) for _ in range(n)]
        yield 'nearest', distances, 1 - j % 2
