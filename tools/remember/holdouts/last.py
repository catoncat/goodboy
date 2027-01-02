"""An independent algebraic task for frozen learners."""
from functools import lru_cache
from random import Random


def make():
    # Rank of the n-by-n matrix over F2. Store a row's bits relative to its
    # pivot, so a large n need never enter a shift or a wide integer.
    masks = (43, 29, 26, 38, 12)

    def query(word):
        n = len(word)
        pivot = bytearray(n)
        rank = 0
        for i, symbol in enumerate(word):
            row = masks[symbol] & ((1 << min(6, n - i)) - 1)
            while row:
                first = (row & -row).bit_length() - 1
                column = i + first
                if not pivot[column]:
                    pivot[column] = row >> first
                    rank += 1
                    break
                row ^= pivot[column] << first
        return n - rank

    # Independently enumerate admissible assignments to six consecutive
    # unknowns. Before any equations, every five-bit right boundary is free.
    supports = ((0, 1, 3, 5), (0, 2, 3, 4), (1, 3, 4), (1, 2, 5), (2, 3))
    admissible = tuple(tuple(x for x in range(64)
                             if sum((x >> j) & 1 for j in offsets) % 2 == 0)
                       for offsets in supports)
    start = (1 << 32) - 1

    @lru_cache(maxsize=None)
    def step(state, symbol):
        # Bit t of state says boundary t has a completion on the left.
        # These boundaries form a subspace of F2^5 (374 subspaces total).
        # All nonempty fibers have equal size by linearity. Boundary zero
        # enforces the truncation at this exact prefix. Its fiber doubles
        # precisely when both values of the outgoing variable are possible.
        following = 0
        zero_fiber = 0
        for assignment in admissible[symbol]:
            if (state >> (assignment % 32)) & 1:
                tail = assignment >> 1
                following |= 1 << tail
                zero_fiber += int(tail == 0)
        return following, zero_fiber - 1

    goodboy = """fn main() {
    let masks = new u32[5u];
    masks[0u] = 43u;
    masks[1u] = 29u;
    masks[2u] = 26u;
    masks[3u] = 38u;
    masks[4u] = 12u;
    while true {
        let word = read_line();
        if eof() { break; }
        let n = len(word);
        var basis = 0u;
        var free = 0u;
        each i in n {
            let remaining = n - i;
            var row = masks[word[i] - 48u];
            if remaining < 6u { row = row & ((1u << remaining) - 1u); }
            while row != 0u {
                let col = trailing_zeros(row);
                let shift = col * 5u;
                let pivot = (basis >> shift) & 31u;
                if pivot == 0u {
                    // Column zero expires immediately. Later pivots are
                    // at most five bits long when aligned to their column.
                    if col != 0u { basis = basis | ((row >> col) << shift); }
                    break;
                }
                row = row ^ (pivot << col);
            }
            free = free + u32(row == 0u);
            basis = basis >> 5u;
        }
        print(show(free));
    }
}
"""

    def sample(seed, n, mode):
        if n < 0 or mode not in (0, 1, 2):
            raise ValueError((n, mode))
        rng = Random(seed)
        if mode == 0:
            return [rng.randrange(5) for _ in range(n)]
        if mode == 1:
            return rng.choices(range(5), weights=(28, 24, 2, 3, 3), k=n)
        word = []
        while len(word) < n:
            word.extend([rng.choice((2, 3, 4))] * rng.randint(3, 19))
            word.extend(rng.choices((0, 1), k=rng.randint(2, 8)))
        return word[:n]

    note = (
        '带状方程组的自由度。长度为 n 的输入确定 n 个二元域上的齐次线性方程，'
        '未知数为 x[0] 到 x[n-1]，越过右端的未知数固定为零。第 i 个符号'
        '选择一组偏移，方程要求对应的所有 x[i+偏移] 异或为零。符号 0 到 4 '
        '对应的偏移集合依次是 {0,1,3,5}、{0,2,3,4}、{1,3,4}、{1,2,5}、{2,3}。'
        '求解空间的维数 d，即恰有 2 的 d 次方个解。空串为零。'
        '常规算法按行做二元高斯消元，将相邻五列仍有效的主元行各用五位表示，'
        '合放在一个 u32 中。每行至多消去五个主元，然后整个窗口右移五位。'
        '全零行每次贡献一个自由度，计数上限为 n。'
    )
    return len(masks), query, start, step, goodboy, sample, note
