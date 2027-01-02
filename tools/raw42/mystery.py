"""An independent ordered-pair workload for offline experiments."""
from random import Random


def task(seed: int):
    rng = Random(f"invoice-rates/{seed}")
    filing = rng.randrange(17, 44)
    replay = rng.randrange(3, 14)
    upgrade = rng.randrange(21, 63)
    legacy = rng.randrange(7, 20)
    customs = rng.randrange(13, 38)

    pair_source = f"""fn charge(a: u32, b: u32) -> u32 {{
    let writer = a & 3u;
    let reader = b & 3u;
    let origin = (a >> 2u) & 3u;
    let destination = (b >> 2u) & 3u;
    let samples = 1u + (a >> 4u);
    let endpoints = 1u + (b >> 4u);
    var fee = {filing}u + samples * endpoints * {replay}u;
    if writer < reader {{
        fee = fee + (reader - writer) * samples * {upgrade}u;
    }}
    if writer > reader {{
        fee = fee + (writer - reader) * endpoints * {legacy}u;
    }}
    if origin != destination {{
        fee = fee + (samples + endpoints) * {customs}u;
    }}
    return fee;
}}
"""

    def charge(a: int, b: int) -> int:
        old_size, old_profile = divmod(a, 16)
        new_size, new_profile = divmod(b, 16)
        old_country, old_format = divmod(old_profile, 4)
        new_country, new_format = divmod(new_profile, 4)
        copies, ports = old_size + 1, new_size + 1
        gap = new_format - old_format
        return (filing + replay * copies * ports
                + upgrade * copies * max(gap, 0)
                + legacy * ports * max(-gap, 0)
                + customs * (copies + ports) * (old_country != new_country))

    note = (
        "An invoice exchange certifies every earlier member's outbound examples "
        "against each new member's inbound endpoints exactly once, in enrollment "
        "order. A six-bit member profile records the format revision in bits 0–1, "
        "tax jurisdiction in bits 2–3, and service tier minus one in bits 4–5. "
        "Tier t requires t outbound samples and t inbound endpoints. Each pair "
        f"costs {filing} cents to file plus {replay} per sample and endpoint "
        f"combination. Lifting an older example costs {upgrade} per sample per "
        f"revision. Testing an older reader costs {legacy} per endpoint per "
        f"revision. Cross-border review adds {customs} per sample and per "
        "endpoint. Sum the fees for all i < j modulo 2^32. Equal profiles "
        "still describe separate enrollments."
    )
    return pair_source, charge, note


def events(seed: int, n: int, mode: int) -> list[int]:
    if n < 0 or mode not in (0, 1, 2):
        raise ValueError('expected a nonnegative length and mode 0, 1 or 2')
    rng = Random(f"enrollments/{seed}/{mode}")
    if mode == 0:
        return [rng.randrange(64) for _ in range(n)]
    out = []
    if mode == 1:
        while len(out) < n:
            # One reseller enrolls a group on the same regional product.
            profile = rng.randrange(16)
            default = rng.randrange(4)
            length = min(n - len(out), rng.randrange(23, 142))
            for _ in range(length):
                tier = default if rng.randrange(8) else rng.randrange(4)
                out.append(16 * tier + profile)
    else:
        # A staged format rollout with a few late and early adopters.
        market = rng.randrange(4)
        for i in range(n):
            revision = (4 * i) // n if rng.randrange(7) else rng.randrange(4)
            region = market if rng.randrange(3) else rng.randrange(4)
            tier = rng.choice((0, 0, 0, 1, 1, 2, 3))
            out.append(16 * tier + 4 * region + revision)
    return out
