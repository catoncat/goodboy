"""Independent application for a frozen sequence model."""
from functools import lru_cache
from random import Random


def make():
    # Direct parsing at phrase boundaries. The input buffer also supplies
    # the lookahead byte needed to extend the dictionary after an emission.
    alphabet = (bytes([0]), bytes([1]), bytes([2]))

    def query(word):
        data = bytes(word)
        book = set(alphabet)
        bits = 0
        begin = 0
        while begin < len(data):
            end = begin + 1
            while end < len(data) and data[begin:end+1] in book:
                end += 1
            bits += 3
            if end < len(data):
                if len(book) == 7:
                    bits += 3
                    book = set(alphabet)
                else:
                    book.add(data[begin:end+1])
            begin = end
        return bits

    # Independent streaming verifier. Identify a phrase by its position
    # in a ternary tree. The root is zero, its children are 1, 2 and 3.
    # Only nonsingletons need a membership bit. The output length pays
    # for the unfinished phrase as soon as it starts, so no EOF action
    # is needed and every prefix already has its exact observation.
    start = (0, 0)

    @lru_cache(maxsize=None)
    def step(state, symbol):
        present, node = state
        single = symbol + 1
        if node == 0:
            return (0, single), 3
        child = node * 3 + single
        if (present >> child) & 1:
            return (present, child), 0
        if present.bit_count() == 4:
            return (0, single), 6
        return (present | (1 << child), single), 3

    goodboy = """fn main() {
    // A phrase ID and a sample index the extension directly. A zero slot
    // is empty because all learned phrases have codes between 3 and 6.
    let extend = new u32[21u];
    let touched = new u32[4u];
    while true {
        let samples = read_line();
        if eof() { break; }
        let n = len(samples);
        if n == 0u { print(show(0u)); continue; }
        var phrase = samples[0u] - 48u;
        var used = 0u;
        var emitted = 0u;
        each j in n - 1u {
            let value = samples[j + 1u] - 48u;
            let slot = 3u * phrase + value;
            let next = extend[slot];
            if next != 0u { phrase = next; continue; }
            emitted = emitted + 1u;
            if used == 4u {
                emitted = emitted + 1u;
                extend[touched[0u]] = 0u;
                extend[touched[1u]] = 0u;
                extend[touched[2u]] = 0u;
                extend[touched[3u]] = 0u;
                used = 0u;
            } else {
                extend[slot] = used + 3u;
                touched[used] = slot;
                used = used + 1u;
            }
            phrase = value;
        }
        each j in used { extend[touched[j]] = 0u; }
        print(show((emitted + 1u) * 3u));
    }
}
"""

    def sample(seed, n, mode):
        if n < 0 or mode not in (0, 1, 2):
            raise ValueError((n, mode))
        rng = Random(seed)
        if mode == 0:
            return [rng.randrange(3) for _ in range(n)]
        if mode == 1:
            level = rng.randrange(3)
            out = []
            while len(out) < n:
                out.extend([level] * rng.randint(9, 127))
                level = (level + rng.randint(1, 2)) % 3
            return out[:n]
        a, b, c = rng.sample(range(3), 3)
        cycle = (a, a, b, c, b, c, a, c, a, b, b)
        return [cycle[j % len(cycle)] if rng.randrange(37) else rng.randrange(3)
                for j in range(n)]

    note = (
        '三态记录仪的压缩位数。每行独立编码，初始字典只有单个读数 0、1、2，'
        '编码也分别为 0、1、2。每个编码占三位。每次从未读部分取字典内最长前缀，'
        '输出其编码并消费该前缀。若仍有未读数据，把刚消费的前缀和下一个读数'
        '拼成新词，按加入顺序分配编码 3 到 6。这个读数仍留给下次消费。'
        '若需要加词时字典已满，则额外输出清空码 7，恢复初始字典并放弃本次加词。'
        '末尾不补齐字节，不发结束码，空行占零位。输出总位数的低 32 位。'
        '常规基线用当前词码和新读数直接查 21 个扩展槽，另记四个修改位置，'
        '清空时只重置这些槽。每个读数只做一次扩展查询，跨行复用两张小表。'
    )
    return 3, query, start, step, goodboy, sample, note
