"""Two private test sets. Only problems() is public."""
import random as _random

__all__ = ["problems"]

_SET_1 = tuple(tuple(row.split()) for row in """\
envelope +ma-xyy*xny1
envelope +a-mxyayx
envelope n+xy+1a-xy
envelope -m*xy-yxmx0
envelope -*a+x1mayxy
envelope -m+x*yy*axynxy
pulse -*xayy
pulse *-xym1x
pulse -a+*xy1a+y1
pulse *+x1n-xyay
pulse +*xm0-y1nxy
pulse +a-*yy*x+x1y
stock +nxmy0y
stock +a-xny1my0
stock +-m-+xy10nxya-xy
stock -x*nya+x1y
stock -*mx1my0a-xy
stock +n+xym-xy1*axy
lattice -+*xx*xyy
lattice +*-x1+xy1
lattice ++*-xy-xyxy
lattice -*x-*yy1y
lattice -*+xy+xy*x+y1
lattice -*+*xy1-xyx
chase ++-a+xyxy1
chase +y*a--xy1x
chase ++m+xy-yxa--xy1x
chase +na+xya-x1y
chase +*x-yxa+yx
chase +*m-yxa+y1nx-y1x
coupling +a-*xyyx
coupling +*+xynx1y
coupling +m*xy+y1nxy
coupling -a+*xynxymy0
coupling -*x+ya-xy1
coupling *-xny0+ymx1
clearing +mxynx1
clearing *nxym1-yx
clearing ++mx-1yny+x1y
clearing *a-xm1ynxy
clearing -n+xy*xymy-1x
clearing -*mxym+x10ay
fold a--axy1
fold +-a+xya-x1x
fold -a+a+x1yny1
fold +*a-xa-yxny1x
fold +a--n*xy-yxxyy
fold *a-ya+x1a+yx
gate m*xy-xy
gate -n*xx+ay1x
gate m+xyn*xy1
gate +nmxya-xyx
gate -*ynaxmy1x
gate +mn-x1yn+xy1ay
drift +x*y+x1
drift ++xxa-yx
drift -*x-x1*y+x1
drift +a-+xxynxy
drift -*y+x1m-xy1
drift -*+x1+x1*a+yxy
balance -axnxy
balance -*yya+*xy1
balance *a-xyn+xy1
balance -n*xy+axyay
balance +a-*xx*xymx-y1
balance -ma+xy*xynx-1y
""".splitlines())

_SET_2 = tuple(tuple(row.split()) for row in """\
envelope -a+xy*mx1-y1
envelope -mya+x1nyx
envelope +n*xy+xya-y1
envelope *mx-y1a+xy
envelope a+*n+x1yyx
envelope -m*axy*+x1+x1a+yx
pulse +*axyx
pulse -*xa-y1a-xy
pulse *+y1a-+xy1
pulse -a-*xyxn+x1y
pulse +*m-yx0+yxa+x1
pulse -*mxyn+xy1ay
stock +n+xy-0ymx0
stock +xa-ym-x10
stock ++nay+x1m-yx0x
stock -*yn+x1ymxa+xy
stock +m-xy0*axny1
stock -a+ymx1*ny-x1x
lattice +*xy*y-y1
lattice ++*+x1-y1y1
lattice -*xx*+y1-y1
lattice -*y+*xxyx
lattice +*+x1+x1*y-xy
lattice ++*x-*xyy*yy1
chase +a-x1a-yx
chase -x*a+yxy
chase +a-+xy1*nx-1yy
chase -na-yxa+y1*xx
chase -*+xya-x1*yy
chase -a-xny0my+x1
coupling *-ax1+y1
coupling -*x+ay1*yy
coupling +n*xy-x1nmy-0axax
coupling +*m+x1ynx-y1y
coupling +a-*y+xymx01
coupling *+mx0y-ny1x
clearing -nxym+y10
clearing +*m-xy1ny0x
clearing -nx+1y*m-xyyx
clearing *mxya-yn1x
clearing -m*xy+x1n+xy+y1
clearing -*n+x1yaymx1
fold +a-+x1aynxy
fold -+a-yxa+-1yxy
fold -a-a-y1xa+x1
fold -a+ya+xymx0
fold -a+*xya+y1*xnxy
fold *a+xa-y1-yx
gate n*xy+1x
gate +m*yy-*xyxx
gate +n-yxm*xy0*xy
gate -mnxy-1a+xy*xy
gate -*xmaynx-xy*yy
gate -*nm+x1ym-yx0axy
drift -y*x+y1
drift -a++xyyx
drift -*y-x1*x+x1
drift -n++xxy+y1ax
drift +*+xym-y10x
drift +*-y1-y1*xa-xy
balance +a+xyny0
balance +-*xxa-+*xyy1nxy
balance +*a+x1m-xy0y
balance +m*xy-ayx*axy
balance -a-*ynxyx*mx+y1x
balance +na-xy*xymx+1y
""".splitlines())

_SWAP = str.maketrans("xy", "yx")


def problems(split, seed):
    """Return 66 fresh (category, prefix_program) pairs, with a fixed opener."""
    if type(split) is not int or split not in (1, 2):
        raise ValueError("split must be 1 or 2")
    if type(seed) is not int or not 0 <= seed < (1 << 32):
        raise ValueError("seed must be an unsigned 32-bit integer")
    data = _SET_1 if split == 1 else _SET_2
    rng = _random.Random((split << 32) | seed)
    rest = [(label, expr.translate(_SWAP) if rng.getrandbits(1) else expr)
            for label, expr in data[1:]]
    rng.shuffle(rest)
    return [data[0]] + rest
