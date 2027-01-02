"""A folded 12-row Hadamard design."""
def design():
    squares = {i*i % 11 for i in range(1,11)}
    rows = [0]
    for i in range(11):
        rows.append(sum(1 << j for j in range(8) if (j-i)%11 in squares))
    return tuple(v for x in rows for v in (x,x^255))

ROWS = design()

def probe(ask):
    for x in ROWS:
        ask(x)
