"""Sealed Estuary openings for a 224-tick run.

Seeds were drawn once, independently of the schedules and without town runs.
Keep labels with the evaluator. Only the seed and ordered edits enter a run.
"""

FIELDS, SCHOOL, ORCHARD = 0, 1, 2
OVENS, STALLS, WORKSHOP = 3, 4, 5
DOCKS, HALL, TEAHOUSE = 6, 7, 8

Edit = tuple[int, int, int, int]


def outage(start: int, site: int, length: int) -> Edit:
    """The first closed tick is start. The first open tick is start + length."""
    return (start, 0, site, length)


def invite(tick: int, person: int, destination: int) -> Edit:
    return (tick, 2, person, destination)


def request(tick: int, person: int) -> Edit:
    return (tick, 3, person, 0)


def cases() -> list[tuple[str, int, list[Edit]]]:
    return [
        ("w01", 1179543034, []),
        ("w02", 2015352433, [
            outage(81, FIELDS, 18), outage(95, DOCKS, 4),
            request(96, 14), invite(99, 8, FIELDS),
        ]),
        ("w03", 539513885, [
            invite(66, 26, TEAHOUSE), request(69, 26),
            invite(90, 26, DOCKS), request(93, 18),
        ]),
        ("w04", 471688646, [
            outage(182, TEAHOUSE, 5), invite(183, 10, HALL),
            invite(183, 35, HALL), request(185, 35),
        ]),
        ("w05", 1821985757, [
            invite(117, 18, TEAHOUSE), invite(117, 31, TEAHOUSE),
            outage(118, DOCKS, 4), request(120, 31),
        ]),
        ("w06", 1588748529, [request(30, 37), request(31, 32), request(37, 37)]),
        ("w07", 789371009, [
            outage(41, OVENS, 20), invite(43, 25, STALLS),
            request(51, 22), request(54, 2), invite(61, 25, OVENS),
        ]),
        ("w08", 1580434088, [
            outage(156, WORKSHOP, 9), invite(157, 11, DOCKS),
            request(160, 11), invite(166, 27, WORKSHOP),
        ]),
        ("w09", 692776240, [request(88, 13), outage(89, OVENS, 6), request(95, 13)]),
        ("w10", 796794090, [outage(149, ORCHARD, 16), outage(165, FIELDS, 8)]),
        ("w11", 996840679, [
            outage(209, DOCKS, 16), invite(211, 34, FIELDS),
            request(220, 7), request(224, 39),
        ]),
        ("w12", 911730635, [outage(70, OVENS, 10)]),
        ("w13", 694857561, [
            invite(126, 1, STALLS), invite(126, 23, STALLS),
            request(129, 23), invite(134, 23, TEAHOUSE),
        ]),
        ("w14", 1691089217, [
            outage(7, FIELDS, 4), request(11, 36),
            outage(123, OVENS, 8), invite(131, 9, OVENS), request(132, 5),
        ]),
        ("w15", 1813990701, [
            outage(14, ORCHARD, 9), invite(15, 4, STALLS),
            invite(18, 28, STALLS), request(21, 28),
        ]),
        ("w16", 84094469, []),
        ("w17", 1568587316, []),
        ("w18", 1875579247, [outage(109, WORKSHOP, 12), outage(133, WORKSHOP, 5)]),
        ("w19", 124233797, [
            outage(91, STALLS, 11), invite(92, 15, HALL),
            invite(92, 33, HALL), request(95, 15), request(103, 29),
        ]),
        ("w20", 1751217197, [
            invite(141, 19, HALL), invite(141, 20, HALL),
            invite(197, 19, HALL), invite(197, 20, HALL),
        ]),
        ("w21", 352478955, []),
        ("w22", 1463679107, []),
        ("w23", 1158521894, []),
        ("w24", 141694569, []),
        ("w25", 76450241, []),
        ("w26", 1577890272, [
            outage(55, HALL, 4), invite(55, 6, SCHOOL),
            invite(56, 24, SCHOOL), invite(59, 6, HALL),
        ]),
        ("w27", 1259042042, [outage(1, DOCKS, 6)]),
        ("w28", 1929073298, [
            outage(201, FIELDS, 12), invite(202, 0, DOCKS),
            request(205, 38), invite(213, 0, FIELDS),
        ]),
        ("w29", 1886389452, [
            invite(24, 16, SCHOOL), outage(26, SCHOOL, 8),
            invite(27, 5, ORCHARD), invite(27, 16, ORCHARD),
        ]),
        ("w30", 1704094633, [
            invite(48, 17, HALL), outage(49, HALL, 3),
            invite(50, 14, WORKSHOP), invite(50, 17, WORKSHOP),
            request(53, 14),
        ]),
        ("w31", 1674832847, [request(77, 12)]),
        ("w32", 2078984833, [
            invite(3, 3, SCHOOL), invite(3, 21, SCHOOL),
            invite(4, 30, SCHOOL),
        ]),
    ]
