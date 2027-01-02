"""Two event-stream programs paired with the original Goodboy and Python tasks."""
from hashlib import sha256
from pathlib import Path
from random import Random
import sys

_RAW = Path(__file__).resolve().parents[1] / 'raw42'
sys.path.insert(0, str(_RAW))
try:
    import mystery
    import mystery2
finally:
    sys.path.pop(0)


def _invoice(seed):
    # Replay the original tariff draw. The first field occupies the low bits.
    rng = Random(f'invoice-rates/{seed}')
    filing = rng.randrange(17, 44)
    replay = rng.randrange(3, 14)
    upgrade = rng.randrange(21, 63)
    legacy = rng.randrange(7, 20)
    customs = rng.randrange(13, 38)
    return f"""stream invoice(revision: 0..3, country: 0..3, tier: 1..4)
let testing = {filing} + {replay} * a.tier * b.tier
let steps = gap(a.revision, b.revision)
let upgrade = {upgrade} * a.tier * steps if a.revision < b.revision else 0
let legacy = {legacy} * b.tier * steps if a.revision > b.revision else 0
let border = {customs} * (a.tier + b.tier) if a.country != b.country else 0
total = sum testing + upgrade + legacy + border for a,b in invoice where a before b
"""


def _radio(seed):
    rng = Random(seed)
    radius = rng.randint(3, 5)
    knee = rng.randint(4, 6)
    rate = rng.randint(3, 8)
    return f"""stream radio(amplitude: 1..8, channel: 0..7)
let distance = gap(a.channel, b.channel)
let gain = 9 - b.amplitude
let overlap = {radius} - min({radius}, distance)
let leakage = a.amplitude * a.amplitude * gain * (1 + overlap * overlap)
let excess = (max(a.amplitude, {knee}) - {knee}) * gain
let surcharge = {rate} * (2 - min(2, distance)) * excess * excess
total = sum leakage + surcharge for a,b in radio where a before b
"""


def cases():
    seed = int(sha256((_RAW / 'discover.py').read_bytes()).hexdigest()[:16], 16)
    rows = []
    for label, render, original in [('invoice', _invoice, mystery), ('radio', _radio, mystery2)]:
        old_charge, fee, _ = original.task(seed)
        rows.append((label, render(seed), fee, original.events, old_charge))
    return rows
