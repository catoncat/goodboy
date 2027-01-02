"""Independent append-only program and a reference tariff."""


def case():
    source = """stream screenings(language: 1..4, reels: 1..3, edition: 0..2)
allow append
observe total
let translation = 0 if a.language == b.language else 4
let captions = 2 + translation if b.edition == 1 else 0
let narration = 6 + 2 * translation if b.edition == 2 else 0
total = sum a.reels * (1 + captions + narration) for a,b in screenings where a before b
"""
    note = (
        "A short-film exchange enrolls one director and their film at a time. "
        "Each new director receives all earlier films in their chosen edition. "
        "The director's language is also the language of their own film. "
        "Delivery costs one cent per reel. Edition 0 keeps the original. "
        "Edition 1 adds captions for 2 cents per reel in the same language "
        "or 6 cents in another language. Edition 2 adds audio description "
        "for 6 or 14 cents per reel respectively. Report cumulative cents "
        "modulo 2^32."
    )

    def fee(a: int, b: int) -> int:
        reels = 1 + (a // 4) % 3
        edition = (b // 12) % 3
        prices = (1, 3, 7) if a % 4 == b % 4 else (1, 7, 15)
        return reels * prices[edition]

    return source, fee, note
