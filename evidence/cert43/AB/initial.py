# Paley order 12, with the opposite rows.
def build():
    h=[0]+[sum(1<<j for j in range(8) if (j-i)%11 not in (1,3,4,5,9)) for i in range(11)]
    return tuple(h+[255^x for x in h])
ROWS=build()
def probe(ask):
    for x in ROWS:
        ask(x)
